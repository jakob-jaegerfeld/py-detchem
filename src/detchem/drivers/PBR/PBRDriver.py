"""DETCHEMPBR driver and TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    PBR(
        parameters=PBRParameters(
            geometry=PBRGeometry(
                reactor="cylindrical",
                radius=0.025,
                sections=[PBRSection(length=0.05, wall_temp=1200, surf_chem=True)],
                wall=PBRWall(wall_thickness=0.01),
            ),
            initial=PBRInitial(T=500, P=1e5, velocity=0.1, massfracs={"N2": "*"}),
            process=PBRProcess(isothermal=True),
        ),
        surface=surface_mech,
        species_database=species_db,
    )

Canonical Python field names use underscores (``wall_temp``, ``gas_chem``, …).
Section ``Fcat/geo`` is ``Fcat_geo`` in Python. DETCHEM aliases are applied at render.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import Literal, NotRequired, TypedDict

import numpy as np

from detchem.custom_types import SimulationResult, UnityFraction
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver, RunDriverArgs
from detchem.drivers.Equil import Equil, EquilParameters, EquilResult
from detchem.drivers.PBR.render_pbr import parameters_to_application_nodes
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import (
    ChemsurfParams,
    SurfaceModelParameters,
)
from detchem.drivers.utils.OutputResources import OutputResources
from detchem.drivers.utils.run_multiple import run_multiple
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath
from detchem.sensitivities.degree_of_rate_control import (
    _DELTA_H,
    _RELATIVE_PERTURBATION,
)
from detchem.sensitivities.reaction_order import (
    _RELATIVE_PERTURBATION as _REACTION_ORDER_RELATIVE_PERTURBATION,
)


class PBROutput(OutputResources):
    """Load DETCHEMPBR Tecplot ``.plt`` outputs (fileNr default 1 → ``00001``)."""

    csv_definitions: dict[str, ParseCSVParams] = {
        "PBR-molefracs00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-massfracs00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-coverages00001.plt": {
            "delimiter": r"\s+",
            # TITLE/VARIABLES preamble + ZONE line (header is the VARIABLES list).
            "skiprows": [0, 1, 2, 4],
        },
        "PBR-transfer-coeff00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-flow-number00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-concentrations00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
    }

    def _plt(self, key: str) -> IParsedCSV:
        parse_csv_definition: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_definition)

    @property
    def molefracs(self) -> IParsedCSV:
        return self._plt("PBR-molefracs00001.plt")

    @property
    def massfracs(self) -> IParsedCSV:
        return self._plt("PBR-massfracs00001.plt")

    @property
    def coverages(self) -> IParsedCSV:
        return self._plt("PBR-coverages00001.plt")

    @property
    def transfer_coeff(self) -> IParsedCSV:
        return self._plt("PBR-transfer-coeff00001.plt")

    @property
    def flow_number(self) -> IParsedCSV:
        return self._plt("PBR-flow-number00001.plt")

    @property
    def concentrations(self) -> IParsedCSV:
        return self._plt("PBR-concentrations00001.plt")

    @property
    def conversion(self) -> IParsedCSV:
        """Species conversion along the bed from molar flows ``fdot * X``.

        Uses the 1D ``PBR-molefracs`` profile (no radial integration). For each
        mole-fraction column ``X*``::

            n_dot(z) = fdot(z) * X(z)
            conversion(z) = 1 - n_dot(z) / n_dot(z_in)

        Inlet is the first axial station. Species with zero inlet molar flow are
        reported as ``0.0``.
        """
        molefracs = self.molefracs
        if molefracs is None:
            raise ValueError("molefracs CSV not loaded; cannot compute conversion.")
        if "fdot" not in molefracs.dtype.names:
            raise ValueError("molefracs has no 'fdot' column; cannot compute conversion.")

        species_columns = [col for col in molefracs.dtype.names if col.startswith("X")]
        if not species_columns:
            raise ValueError("molefracs has no species columns; cannot compute conversion.")

        dtype = np.dtype([("z", np.float64)] + [(spec, np.float64) for spec in species_columns])
        result = np.empty(len(molefracs), dtype=dtype)
        result["z"] = molefracs["z"]

        fdot = np.asarray(molefracs["fdot"], dtype=float)
        fdot_in = float(fdot[0])

        for col in species_columns:
            x = np.asarray(molefracs[col], dtype=float)
            n_dot_in = fdot_in * float(x[0])
            if n_dot_in == 0.0:
                result[col] = 0.0
            else:
                result[col] = 1.0 - (fdot * x) / n_dot_in

        return result

    def __repr__(self) -> str:
        return f"PBROutput(cwd={self.cwd!r})"


type PBRResult = SimulationResult[PBROutput]


class PBRSection(TypedDict):
    """Maps to one ``<SECTION>`` under ``<GEOMETRY>``."""

    length: float | str
    wall_temp: NotRequired[float | str]
    ignition_temp: NotRequired[float | str]
    gas_chem: NotRequired[bool]
    surf_chem: NotRequired[bool]
    mechID: NotRequired[int]
    particle_geometry: NotRequired[str]
    Fcat_geo: NotRequired[float | str]
    particle_diameter: NotRequired[float | str]
    particle_length: NotRequired[float | str]
    porosity: NotRequired[float | str]
    particle_therm_conductivity: NotRequired[float | str]
    area_to_volume_ratio: NotRequired[float | str]
    pressure_drop_method: NotRequired[int]
    emissivity: NotRequired[float | str]


class PBRWall(TypedDict):
    """Maps to ``<WALL>`` under ``<GEOMETRY>``."""

    wall_thickness: NotRequired[float | str]
    thermal_conductivity_wall: NotRequired[float | str]
    heat_trans_coeff_outside: NotRequired[float | str]
    overall_heat_trans_coeff: NotRequired[float | str]
    heat_flux: NotRequired[float | str]
    jacket_diameter: NotRequired[float | str]
    wall_nusselt_number_method: NotRequired[int]
    fluid_solid_transfer_cal_method: NotRequired[int]
    radial_solid_cal_method: NotRequired[int]
    radial_fluid_cal_method: NotRequired[int]
    Biot_number_cal_method: NotRequired[int]
    Overall_U_cal_method: NotRequired[int]
    plug_wall_heat_trans_method: NotRequired[int]


class PBRGeometry(TypedDict):
    """Maps to ``<GEOMETRY>``."""

    reactor: NotRequired[str]
    radius: NotRequired[float | str]
    second_dimension: NotRequired[float | str]
    sections: list[PBRSection]
    wall: NotRequired[PBRWall]


class PBRInitial(TypedDict):
    """Maps to ``<INITIAL>``."""

    T: float | str
    velocity: float | str
    P: NotRequired[float | str]
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]


class PBRProcess(TypedDict):
    """Maps to ``<PROCESS>``."""

    isothermal: NotRequired[bool]
    adiabatic: NotRequired[bool]
    mass_transfer: NotRequired[bool]
    cov_relax: NotRequired[float | str]
    pseudo_homogeneous: NotRequired[bool]
    T_solid_balance: NotRequired[bool]
    continuity_eq: NotRequired[bool]
    axial_T_profile: NotRequired[bool]
    shell_side_energy_equation: NotRequired[bool]
    surf_units_mol_m3_sec: NotRequired[bool]
    pressure_drop_eq: NotRequired[bool]
    real_gas: NotRequired[bool]


class PBRSolver(TypedDict):
    """Maps to ``<SOLVER>``."""

    atol: NotRequired[float | str]
    rtol: NotRequired[float | str]
    h: NotRequired[float | str]
    hmax: NotRequired[float | str]
    max_iter: NotRequired[float | str]
    IPos: NotRequired[int]


class PBROutputParams(TypedDict):
    """Maps to ``<OUTPUT>``."""

    fileNr: NotRequired[int]
    dz_out: NotRequired[float | str]
    write_molefractions: NotRequired[bool]
    write_massfractions: NotRequired[bool]
    write_coverages: NotRequired[bool]
    write_concentrations: NotRequired[bool]
    write_transfer_coeff: NotRequired[bool]
    write_flow_number: NotRequired[bool]


type TProfilePoint = list[float]


class PBRParameters(TypedDict):
    """Python model of ``pbr.inp`` application sections."""

    geometry: PBRGeometry
    initial: PBRInitial
    process: NotRequired[PBRProcess]
    t_profile: NotRequired[list[TProfilePoint]]
    solver: NotRequired[PBRSolver]
    output: NotRequired[PBROutputParams]
    surface_model: NotRequired[SurfaceModelParameters]


class PBR(DetchemDriver[PBRParameters, PBROutput]):
    """Run and post-process DETCHEMPBR simulations."""

    binary_name = "pbr"
    parameters_type = PBRParameters
    output_resources_class = PBROutput

    def _parse_input_file(self, parameters: str) -> PBRParameters:
        raise NotImplementedError("Parsing pbr.inp / simulation dirs is not implemented yet.")

    def _get_resource_definitions(self):
        raise NotImplementedError

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``pbr.inp``."""
        params = ensure_default_surface_model(
            self.parameters,
            inject=bool(self.surface),
        )
        body = stringify_detchem_node(parameters_to_application_nodes(params))
        content = (
            "{include species.inp}\n"
            + "{include "
            + MECHANISM_FILE_NAME
            + "}\n"
            + body
            + "\n"
        )
        return "pbr.inp", content

    def _axial_surfprobe_drc(
        self,
        kind: Literal["kinetic", "thermodynamic"],
        number_of_axial_positions: int,
        run_driver_args: RunDriverArgs | None = None,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        mode: Literal["adsorbates", "all"] = "adsorbates",
        absolute_perturbation: float = _DELTA_H,
    ) -> dict[str, dict[str, np.ndarray]]:
        pbr_result = self.run(**run_driver_args if run_driver_args else {})
        if not pbr_result.success:
            raise ValueError("Base simulation did not run successfully")

        # Base simulation result
        molefracs = pbr_result.output.molefracs

        # Get the axial positions to sample
        z_nodes = molefracs["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        axial_nodes = molefracs[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        species_columns = [
            col_name for col_name in axial_nodes.dtype.names if col_name.startswith("X")
        ]
        rate_rows: dict[str, list[dict[str, float]]] = {}

        # Createa new Surfprobe instance for each position
        for node in axial_nodes:
            surfprobe_params: SurfprobeParameters = {
                "p": float(node["P"]),
                "molefracs": {
                    spec_name[1:]: float(node[spec_name]) for spec_name in species_columns
                },
                "T": float(node["T_surface"]),
            }
            if "surface_model" in self.parameters:
                surfprobe_params["surface_model"] = self.parameters["surface_model"]
            surfprobe = Surfprobe(
                parameters=surfprobe_params,
                species_database=self.species_database,
                surface=self.surface,
            )

            # Run the corresponding (t)drc function on the surfprpbe instance and parse the results
            if kind == "kinetic":
                drc = surfprobe.kinetic_drc(
                    relative_perturbation=relative_perturbation,
                    run_driver_args={"hide_logs": True},
                )
            else:
                drc = surfprobe.thermodynamic_drc(
                    mode=mode,
                    absolute_perturbation=absolute_perturbation,
                    run_driver_args={"hide_logs": True},
                )
            for rate_key, rxn_dict in drc.items():
                rate_rows.setdefault(rate_key, []).append(
                    {"z": float(node["z"]), **rxn_dict}
                )
            surfprobe.cleanup()

        return {
            rate_key: {
                col: np.asarray([row[col] for row in rows], dtype=float)
                for col in rows[0]
            }
            for rate_key, rows in rate_rows.items()
        }

    def axial_kinetic_drc(
        self,
        number_of_axial_positions: int = 100,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        return self._axial_surfprobe_drc(
            "kinetic",
            number_of_axial_positions,
            run_driver_args=run_driver_args,
            relative_perturbation=relative_perturbation,
        )

    def axial_thermodynamic_drc(
        self,
        number_of_axial_positions: int = 100,
        mode: Literal["adsorbates", "all"] = "adsorbates",
        absolute_perturbation: float = _DELTA_H,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        return self._axial_surfprobe_drc(
            "thermodynamic",
            number_of_axial_positions,
            run_driver_args=run_driver_args,
            mode=mode,
            absolute_perturbation=absolute_perturbation,
        )

    def axial_reaction_order(
        self,
        carrier_gas: str,
        number_of_axial_positions: int = 100,
        relative_perturbation: float = _REACTION_ORDER_RELATIVE_PERTURBATION,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        """Local apparent reaction orders along the bed via Surfprobe.

        Runs the PBR once, samples gas from the 1D ``molefracs`` profile, and at
        each axial station evaluates :meth:`Surfprobe.reaction_order` with
        ``carrier_gas`` as the diluent for mole-fraction exchange at fixed total
        pressure.
        """
        pbr_result = self.run(**run_driver_args if run_driver_args else {})
        if not pbr_result.success:
            raise ValueError("Base simulation did not run successfully")

        molefracs = pbr_result.output.molefracs

        z_nodes = molefracs["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        axial_nodes = molefracs[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        species_columns = [
            col_name for col_name in axial_nodes.dtype.names if col_name.startswith("X")
        ]
        rate_rows: dict[str, list[dict[str, float]]] = {}

        for node in axial_nodes:
            surfprobe_params: SurfprobeParameters = {
                "p": float(node["P"]),
                "molefracs": {
                    spec_name[1:]: float(node[spec_name]) for spec_name in species_columns
                },
                "T": float(node["T_surface"]),
            }
            if "surface_model" in self.parameters:
                surfprobe_params["surface_model"] = self.parameters["surface_model"]
            surfprobe = Surfprobe(
                parameters=surfprobe_params,
                species_database=self.species_database,
                surface=self.surface,
            )
            orders = surfprobe.reaction_order(
                carrier_gas=carrier_gas,
                relative_perturbation=relative_perturbation,
                run_driver_args={"hide_logs": True},
            )
            for rate_key, species_dict in orders.items():
                rate_rows.setdefault(rate_key, []).append(
                    {"z": float(node["z"]), **species_dict}
                )
            surfprobe.cleanup()

        return {
            rate_key: {
                col: np.asarray([row.get(col, np.nan) for row in rows], dtype=float)
                for col in ["z", *dict.fromkeys(k for row in rows for k in row if k != "z")]
            }
            for rate_key, rows in rate_rows.items()
        }

    def equil(
        self,
        number_of_axial_positions: int = 100,
        run_driver_args: RunDriverArgs | None = None,
        cleanup: bool = True,
    ):
        pbr_result = self.run(**run_driver_args if run_driver_args else {})
        if not pbr_result.success:
            raise ValueError("Base simulation did not run successfully")

        molefracs = pbr_result.output.molefracs

        z_nodes = molefracs["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        molefracs_sampled = molefracs[nearest_idx]

        species_columns = [
            col_name
            for col_name in molefracs_sampled.dtype.names
            if col_name.startswith("X")
        ]

        equil_instances: list[Equil] = []
        for row in molefracs_sampled:
            equil_params: EquilParameters = {
                "species": [col_name[1:] for col_name in species_columns],
                "const": ["T", "p"],
                "T": float(row["T_gas"]),
                "p": float(row["P"]),
                "molefracs": {
                    spec_name[1:]: float(row[spec_name]) for spec_name in species_columns
                },
            }
            equil_instances.append(
                Equil(
                    parameters=equil_params,
                    species_database=self.species_database,
                    surface=self.surface,
                )
            )
        equil_results: list[EquilResult] = run_multiple(
            equil_instances, run_driver_args=run_driver_args
        )

        sample = next((r.output.equil for r in equil_results if r and r.success), None)
        if sample is None:
            raise ValueError("All axial Equil runs failed")

        result = np.full(
            len(molefracs_sampled),
            np.nan,
            dtype=[("z", np.float64)] + sample.dtype.descr,
        )
        result["z"] = molefracs_sampled["z"]
        for i, r in enumerate(equil_results):
            if r and r.success:
                result[i] = (result["z"][i], *r.output.equil[0].tolist())
            else:
                print(
                    f"Warning: Equil failed at z={result['z'][i]}: "
                    f"{r.error_message if r else None}"
                )

        if cleanup:
            for equil in equil_instances:
                equil.cleanup()
        return result
