import json
import os
import subprocess
import hashlib
from abc import abstractmethod
from typing import Any, Generator, Generic, Literal, Tuple, TypedDict, NotRequired

from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.Kinetics.GasPhaseMechanism import GasPhaseMechanism
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.DETCHEM_GLOBALS import STDERR_FILE_NAME, STDOUT_FILE_NAME
from detchem.custom_types import ResourceDefinitions, SimulationResult, SimulationStatus, TOutput, TParameters
from detchem.drivers.utils.OutputResources import Logs
from detchem.lib.create_temp_dir import create_tmp_path
from detchem.lib.validate_type_dict import validate_typed_dict
from detchem.config import load_config
from detchem.utils.get_binary_path import get_binary_path

MECHANISM_FILE_NAME = "mechanism.inp"
GASPHASE_MECHANISM_FILE_NAME = "gasphase_mech"
SPECIES_FILE_NAME = "species.inp"
SIMULATION_RESULTS_FILE_NAME = "simulation_results.json"

MechFormat = Literal["legacy", "freeform"]


class DetchemDriver(Generic[TParameters, TOutput]):
    """Base class for DETCHEM application drivers.

    Subclasses set ``parameters_type`` to their TypedDict schema,
    ``output_resources_class`` to the concrete ``OutputResources`` subclass,
    and implement rendering/parsing. Construct with a parameters dict (prefer
    TypedDict call syntax for autocomplete) and optional chemistry objects.
    """

    binary_name: str
    parameters_type: type[TParameters]
    output_resources_class: type[TOutput]

    # State of the driver, independent of running
    parameters: TParameters
    validate_parameters: bool
    surface: dict[str, SurfaceMechanism]
    gasphase: GasPhaseMechanism | None
    mech_format: MechFormat

    # Class vars for running simulations
    cwd: None | str
    result: SimulationResult | None

    def __init__(
        self,
        parameters: TParameters | dict[str, Any] | str,
        *,
        surface: dict[str, SurfaceMechanism] | SurfaceMechanism | None = None,
        gasphase: GasPhaseMechanism | None = None,
        species_database: SpeciesDatabase,
        validate_parameters: bool = True,
        mech_format: MechFormat = "freeform",
    ):
        if mech_format not in ("legacy", "freeform"):
            raise ValueError(
                f"mech_format must be 'legacy' or 'freeform', got {mech_format!r}"
            )
        self.validate_parameters = validate_parameters
        self.gasphase = gasphase
        self.surface = self._normalize_surface(surface)
        self.species_database = species_database
        self.mech_format = mech_format

        if isinstance(parameters, str):
            self.parameters = self._parse_input_file(parameters)
        else:
            if validate_parameters:
                validate_typed_dict(parameters, self.parameters_type)
            self.parameters = parameters  # type: ignore[assignment]

        self.cwd = None
        self.result = None

    @staticmethod
    def _normalize_surface(
        surface: dict[str, SurfaceMechanism] | SurfaceMechanism | None,
    ) -> dict[str, SurfaceMechanism]:
        if surface is None:
            return {}
        if isinstance(surface, SurfaceMechanism):
            name = surface.species_database.surface_site or ""
            return {name: surface}
        return dict(surface)

    def run(
        self,
        timeout: None | float | int = None,
        license_key: None | str = None,
        simulation_dir: None | str = None,
        ignore_cache: bool = False,
        hide_logs: bool = False,
    ) -> SimulationResult[TOutput]:
        result = run_driver(self, timeout, license_key, simulation_dir, ignore_cache, hide_logs)
        # self.cwd is already set by run_driver, so we don't need to set it here.

        self.result = result
        return result

    def render_input_files(self) -> Generator[Tuple[str, str], None, None]:
        yield self._render_application_file()
        yield self._render_species_file()
        yield self._render_thermdata()
        if self.mech_format == "legacy":
            yield from self._render_mechanisms()
        yield self._render_mechanism_inp()
        yield self._render_moldata()


    def cleanup(self):
        if self.cwd is not None:
            try:
                # 1. Delete all files in the working directory
                for file_name in os.listdir(self.cwd):
                    file_path = os.path.join(self.cwd, file_name)
                    if os.path.isfile(file_path):
                        # This if might cause delete to fail, if file is a dir with files in it. But we don't expect that to happen, so we can ignore it.
                        os.remove(file_path)
                # 2. Remove the working directory itself
                os.rmdir(self.cwd)
            except OSError:
                exists = os.path.exists(self.cwd)
                print(f"Failed to remove working directory {self.cwd}. {'Directory does not exist.' if not exists else ''}")
                pass
        else:
            print("No working directory to clean up.")

        self.cwd = None

    def compute_hash(self) -> str:
        hasher = hashlib.sha256()

        # Calculate the hash based on the input files and their contents.
        # This might be yield different hashs for input files that are semantically equivalent but have different formatting.
        # But Detchem might care bout that, so we will just hash the file contents as they are rendered.
        for name, content in self.render_input_files():
            hasher.update(f"{name}:".encode("utf-8"))
            hasher.update(str(content).encode("utf-8"))

        # Return the hash
        return hasher.hexdigest()

    def reset(self):
        self.cwd = None
        self.result = None

    @abstractmethod
    def _parse_input_file(self, parameters: str) -> TParameters:
        # TODO: Dont know if parameters should be allowed to be a path and/or the file_content of the .inp file
        raise NotImplementedError()

    @abstractmethod
    def _get_resource_definitions(self) -> ResourceDefinitions:
        pass

    def _generate_driver_output(self) -> TOutput:
        if self.cwd is None:
            raise RuntimeError("Cannot generate output before a run sets cwd.")
        return self.output_resources_class(self.cwd)


    @abstractmethod
    def _render_application_file(self) -> Tuple[str, str]:
        """Map ``self.parameters`` to the application ``.inp`` file.

        When ``validate_parameters`` is False, implementations should still
        serialize user-provided custom keys into the input file.
        """
        pass

    def _render_thermdata(self) -> Tuple[str, str]:
        return "thermdata", self.species_database.write_thermdata()

    def _render_mechanism_inp(self) -> Tuple[str, str]:
        """Render ``mechanism.inp`` under ``<MECHANISM>``.

        Legacy mode references sidecar ``*_mech`` files via ``file=``.
        Freeform mode inlines reaction nodes (no sidecar files).
        """

        mechanisms = []

        if self.gasphase is not None:
            mechanisms.append(
                {
                    "name": "GASPHASE",
                    "value": [{"name": "file", "value": GASPHASE_MECHANISM_FILE_NAME}]
                }
            )
        for name in self.surface.keys():
            if self.mech_format == "legacy":
                surface_mechanism_value = [
                    {"name": "file", "value": f"{name}_mech"}
                ]
            else:
                # Pre-rendered free-form text as an unnamed child (tag body),
                # not assignment form and not a list of reaction nodes.
                surface_mechanism_value = [
                    {"value": self.surface[name].write_mechanism_new()}
                ]
            mechanisms.append(
                {
                    "name": f'SURFACE name="{name}"',
                    "value": surface_mechanism_value
                }
            )
        return MECHANISM_FILE_NAME, stringify_detchem_node(
            {
                "name": "MECHANISM",
                "value": mechanisms,
            }
        )

    def _render_mechanisms(self):
        if self.gasphase:
            raise NotImplementedError("Gas-phase mechanism rendering is not implemented yet.")
            yield GASPHASE_MECHANISM_FILE_NAME, self.gasphase.write_mechanism_legacy()

        for name, mechanism in self.surface.items():
            yield f"{name}_mech", mechanism.write_mechanism_legacy()

    def _render_moldata(self) -> Tuple[str, str]:
        return "moldata", self.species_database.write_moldata()

    def _render_species_file(self) -> Tuple[str, str]:
        sdb = self.species_database
        gasphase = {
            "name": "GASPHASE",
            "value": [
                {"value": spec_name}
                for spec_name, spec_entry in sdb.species.items()
                if spec_entry.phase == "G"
            ],
        }

        surfaces = []
        for name, mechanism in self.surface.items():
            surface_children = [
                {"value": spec_name}
                for spec_name, spec_entry in mechanism.species_database.species.items()
                if spec_entry.phase == "S"
            ]
            surface_children.append(
                {
                    "name": "INITIAL",
                    "value": [
                        {"value": f"{mechanism.species_database.surface_site} *"}
                    ],
                }
            )
            surfaces.append(
                {
                    "name": (
                        f'SURFACE name="{name}" '
                        f"mol/m2= {mechanism.surface_site_density*1e4:.5e}"
                    ),
                    "value": surface_children,
                }
            )

        content = stringify_detchem_node(
            [
                {"name": "SPECIES", "value": [gasphase, *surfaces]},
            ]
        )
        return SPECIES_FILE_NAME, content

class RunDriverArgs(TypedDict):
    timeout: NotRequired[None | float | int]
    license_key: NotRequired[None | str]
    simulation_dir: NotRequired[None | str]
    ignore_cache: NotRequired[bool]
    hide_logs: bool

def run_driver(
    driver: DetchemDriver[TParameters, TOutput],
    timeout: None | float | int = None,
    license_key: None | str = None,
    simulation_dir: None | str = None,
    ignore_cache: bool = False,
    hide_logs: bool = False,
) -> SimulationResult:
    hash = driver.compute_hash()

    if simulation_dir is not None:
        # If a simulation directory is provided, use it to create a subdirectory named after the hash.
        cwd = os.path.join(simulation_dir, hash)
    else:
        # per default create a temporary directory for the simulations to run in
        cwd = create_tmp_path(dir_name=hash)

    driver.cwd = cwd

    stdout_path = os.path.join(cwd, STDOUT_FILE_NAME)
    stderr_path = os.path.join(cwd, STDERR_FILE_NAME)
    results_json_path = os.path.join(cwd, SIMULATION_RESULTS_FILE_NAME)

    # Check if cwd exists and has the expected output files
    if os.path.exists(cwd):
        if os.path.exists(stdout_path) and os.path.exists(stderr_path) and not ignore_cache:
            return build_result_from_past_simulations(driver, cwd, hide_logs)
        else:
            # If the directory exists but the expected output files are missing or ignore_cache is True,
            # clean up the directory before running the simulation.
            try:
                for file_name in os.listdir(cwd):
                    file_path = os.path.join(cwd, file_name)
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                os.rmdir(cwd)
            except OSError:
                print(f"Failed to clean up existing working directory {cwd}.")
                pass

    # Create the working directory if it doesn't exist
    os.makedirs(cwd, exist_ok=True)

    # create files
    for file_name, file_content in driver.render_input_files():
        with open(os.path.join(cwd, file_name), "w", encoding="utf-8") as f:
            f.write(file_content)

    # Execute binary
    driver_path = get_binary_path(driver.binary_name)
    result: SimulationResult

    if license_key is None:
        license_key = os.environ.get("DETCHEM_LICENSE_KEY")

    try:
        with open(stdout_path, "w") as out, open(stderr_path, "w") as err:
            license_ok = True
            if license_key:
                agreement_result = subprocess.run(
                    [driver_path, "--confirm-agreement", "-k", license_key],
                    cwd=cwd,
                    text=True,
                    check=False,
                    timeout=60,
                )
                license_ok = agreement_result.returncode == 0

            if not license_ok:
                result = SimulationResult(
                    success=False,
                    status=SimulationStatus.LICENSE_FAIL,
                    directory=cwd,
                    logs=Logs(stdout_path, stderr_path),
                    error_message=("DETCHEM license confirmation failed. "),
                    _output=driver._generate_driver_output(),
                )
            else:
                subprocess_result = subprocess.run(
                    [driver_path],
                    cwd=cwd,
                    stdout=out,
                    stderr=err,
                    text=True,
                    check=False,
                    timeout=timeout,
                )
                returncode = subprocess_result.returncode
                logs = Logs(stdout_path, stderr_path)

                from detchem.drivers.Channel import Channel
                if returncode != 0 and (not isinstance(driver, Channel) and "free(): invalid next size (normal)" in Logs(stdout_path, stderr_path).stdout) or "LIMEX-Error" in logs.stdout:
                    result = SimulationResult(
                        success=False,
                        status=SimulationStatus.DRIVER_ERROR,
                        directory=cwd,
                        logs=logs,
                        error_message="Simulation Failed: Please check logs.stderr and logs.stdout for details.",
                        _output=driver._generate_driver_output(),
                    )
                else:
                    result = SimulationResult(
                        success=True,
                        status=SimulationStatus.SUCCESS,
                        directory=cwd,
                        logs=Logs(stdout_path, stderr_path),
                        error_message=None,
                        _output=driver._generate_driver_output(),
                    )
    except subprocess.TimeoutExpired:
        result = SimulationResult(
            success=False,
            status=SimulationStatus.TIMEOUT,
            directory=cwd,
            logs=Logs(stdout_path, stderr_path),
            error_message=(
                f"Simulation Times out in {timeout} s. Increase `timeout` passed to the run function, "
                "modify solver parameters, or simplify mechanism. You can check outputs for partial results."
            ),
        )
    except Exception as e:
        result =  SimulationResult(
            success=False,
            status=SimulationStatus.CRASH,
            directory=cwd,
            logs=Logs(stdout_path, stderr_path),
            error_message=f"Unexpected Error\n{str(e)}",
        )

    # Persist simulation results metadata to JSON
    results_data = {
        "success": result.success,
        "status": result.status.value if hasattr(result.status, "value") else str(result.status),
        "error_message": result.error_message,
        "directory": result.directory,
    }
    with open(results_json_path, "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2)

    return result

def build_result_from_past_simulations(driver: DetchemDriver[TParameters, TOutput], cwd: str, hide_logs: bool = False) -> SimulationResult:
    """
    Build a SimulationResult from existing simulation results in the given directory.
    This function assumes that the directory contains the expected output files (stdout and stderr).
    """
    if not hide_logs:
        print(f"Found existing simulation results for hash {driver.compute_hash()} in {cwd}. Using cached results.")
    stdout_path = os.path.join(cwd, STDOUT_FILE_NAME)
    stderr_path = os.path.join(cwd, STDERR_FILE_NAME)
    results_json_path = os.path.join(cwd, SIMULATION_RESULTS_FILE_NAME)

    if os.path.exists(results_json_path):
        try:
            with open(results_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Convert string status back to SimulationStatus enum if necessary
            try:
                status = SimulationStatus(data["status"])
            except ValueError:
                status = SimulationStatus.CACHE_FAIL

            return SimulationResult(
                # Check again because of potential cache fail
                success=data["success"] if status == SimulationStatus.SUCCESS else False,
                status=status,
                directory=cwd,
                logs=Logs(stdout_path, stderr_path),
                error_message=data.get("error_message"),
                _output=driver._generate_driver_output() if data["success"] else None
            )
        except Exception as e:
            return SimulationResult(
                success=False,
                status=SimulationStatus.CACHE_ERROR,
                directory=cwd,
                logs=Logs(stdout_path, stderr_path),
                error_message=f"Error reading results.json: {str(e)}",
            )
    else:
        # If the results.json file is missing, we cannot determine the success or failure of the previous run.
        return SimulationResult(
            success=False,
            status=SimulationStatus.CACHE_ERROR,
            directory=cwd,
            logs=Logs(stdout_path, stderr_path),
            error_message="Missing results.json file in cached simulation directory. Cannot determine previous run status."
        )


def create_resources():
    pass
