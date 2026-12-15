"""DETCHEMSURFPROBE driver and TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    Surfprobe(
        parameters=SurfprobeParameters(
            surface_model=SurfaceModelParameters(
                Fcatgeo=1,
            ),
            T=1200.0,
            p="1.0d05",
            molefracs={"NO2": 0.1, "N2": 0.9},
        ),
        surface={"Pt": surface_mech},
        species_database=species_db,
    )

Canonical Python field names (``T``, ``p``, ``molefracs``, …). Unit-bearing
DETCHEM members ``T/K`` and ``p/Pa`` are emitted at render time.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

import os
from copy import deepcopy
from typing import Generator, Tuple, TypedDict, NotRequired, Literal

import numpy as np
from detchem.DETCHEM_GLOBALS import STDOUT_FILE_NAME
from detchem.custom_types import SimulationResult, UnityFraction
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver, RunDriverArgs
from detchem.drivers.Surfprobe.render_surfprobe import parameters_to_application_nodes
from detchem.drivers.Surfprobe.surfprobe_stdout import parse_surfprobe_stdout
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import (
    ChemsurfParams,
    SurfaceModelParameters,
)
from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.drivers.utils.run_multiple import run_multiple
from detchem.sensitivities.degree_of_rate_control import perturb_kinetic_parameters, drc, _RELATIVE_PERTURBATION, _DELTA_H, \
    perturb_thermo_parameters, tdrc
from detchem.sensitivities.reaction_order import (
    _RELATIVE_PERTURBATION as _REACTION_ORDER_RELATIVE_PERTURBATION,
    perturb_molefracs_with_carrier,
    reaction_order as compute_reaction_order,
)
from detchem.utils.validate_and_parse_unity_fraction import (
    validate_and_parse_unity_fraction,
)


class SurfprobeOutput(OutputResources):
    """Post-process Surfprobe screen output (no CSV / Tecplot profile)."""

    def __init__(self, cwd: str):
        super().__init__(cwd)
        self._coverages_cache: dict[str, float] | None = None
        self._surface_fluxes_cache: dict[str, float] | None = None

    def _load_coverages(self) -> dict[str, float]:
        if self._coverages_cache is None:
            stdout_path = os.path.join(self._cwd, STDOUT_FILE_NAME)
            with open(stdout_path, "r", encoding="utf-8", errors="replace") as handle:
                _rates, coverages = parse_surfprobe_stdout(handle.read())
            self._coverages_cache = coverages
        return self._coverages_cache

    @property
    def coverages(self) -> dict[str, float]:
        """Steady surface coverages from the ``Coverage after`` stdout block."""
        return self._load_coverages()

    @property
    def surface_fluxes(self) -> dict[str, float]:
        if self._surface_fluxes_cache is None:
            stdout_path = os.path.join(self._cwd, STDOUT_FILE_NAME)
            with open(stdout_path, "r", encoding="utf-8", errors="replace") as handle:
                rates, _coverages = parse_surfprobe_stdout(handle.read())
            self._surface_fluxes_cache = rates
        return self._surface_fluxes_cache

    def __repr__(self) -> str:
        return "SurfprobeOutput(available=['coverages'])"


type SurfprobeResult = SimulationResult[SurfprobeOutput]


class SurfprobeParameters(TypedDict):
    """Python model of ``surfprobe.inp`` application sections.

    Nested keys mirror DETCHEMSURFPROBE tags. Omit optional sections to let the
    renderer skip tags (DETCHEM defaults apply). Composition: provide
    ``molefracs`` or ``massfracs``, not both.
    """

    T: float | str
    p: float | str
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]
    surface: NotRequired[UnityFraction]
    surface_model: NotRequired[SurfaceModelParameters]


class Surfprobe(DetchemDriver[SurfprobeParameters, SurfprobeOutput]):
    """Run and post-process DETCHEMSURFPROBE simulations.

    Parameters
    ----------
    parameters:
        TypedDict (or plain dict) describing ``surfprobe.inp`` sections.
        Prefer ``SurfprobeParameters(...)`` / nested TypedDict constructors for
        IDE autocomplete.
    surface:
        Surface mechanism(s). Pass a single ``SurfaceMechanism`` or a mapping
        from mechanism name to mechanism.
    gasphase:
        Optional gas-phase mechanism.
    validate_parameters:
        When ``True`` (default), validate ``parameters`` against
        ``SurfprobeParameters``. Set ``False`` to pass custom / unmodeled keys
        through to ``_render_application_file``.
    """

    binary_name = "surfprobe"
    parameters_type = SurfprobeParameters
    output_resources_class = SurfprobeOutput

    def render_input_files(self) -> Generator[Tuple[str, str], None, None]:
        yield self._render_application_file()
        yield self._render_species_file()
        yield self._render_thermdata()
        yield from self._render_mechanisms()
        yield self._render_mechanism_inp()
        yield self._render_moldata()

    def _parse_input_file(self, parameters: str) -> SurfprobeParameters:
        raise NotImplementedError(
            "Parsing surfprobe.inp / simulation dirs is not implemented yet."
        )

    def _get_resource_definitions(self):
        return {}


    def kinetic_drc(self,relative_perturbation: float = _RELATIVE_PERTURBATION, run_driver_args: RunDriverArgs | None = None, cleanup: bool = True) -> dict[str, dict[str, float]]:
        # Run baseline simulation once (or inside the loop if self varies per surface)
        base_sim_result = self.run(**run_driver_args if run_driver_args else {})
        if not base_sim_result.success:
            raise ValueError("Base simulation failed, cannot compute kinetic DRC.")

        base_sim_result: dict[str, float] = base_sim_result.output.surface_fluxes
        base_fluxes = np.array(list(base_sim_result.values()))
        columns = list(base_sim_result.keys())

        # {target_rate_name: {reaction_equation: drc_value}} , i.e. {"rate_CO": {"CO(s) + O(S) -> CO2(s) + Pd(s)" : 0.95}}
        combined_drc: dict[str, dict[str, float]] = {col_name: {} for col_name in columns}
        # For multiple surface, the reaction equations will get the prefix of the surface name, e.g., "Pd:reaction_eq" and "Pt:reaction_eq"
        include_surface_prefix = len(self.surface) > 1

        for surface_name, base_mechanism in self.surface.items():
            # Generate perturbed mechanisms (either based on individual reaction or reaction pairs)
            perturbed_mechanisms = perturb_kinetic_parameters(base_mechanism, relative_perturbation=relative_perturbation)

            surfprobe_reaction_equations: list[str] = []
            surfprobe_instances: list[Surfprobe] = []

            for reaction_equation, perturbed_mechanism in perturbed_mechanisms.items():
                # Create a new Surfprobe instance with the perturbed mechanism
                surfprobe = deepcopy(self)
                surfprobe.surface[surface_name] = perturbed_mechanism
                # Keep track of the reaction equation and the corresponding Surfprobe instance (indexes will match)
                surfprobe_reaction_equations.append(reaction_equation)
                surfprobe_instances.append(surfprobe)

            sim_results: list[SimulationResult[SurfprobeOutput] | None] = run_multiple(surfprobe_instances, run_driver_args=run_driver_args)

            # Build data structures for drc() call
            n_pert = len(surfprobe_instances)
            n_cols = len(columns)
            fluxes_perturbed = np.full((n_pert, n_cols), np.nan, dtype=np.float64)

            # Parse simulation results and fill rate_perturbed array
            for row_idx, sim_res in enumerate(sim_results):
                if sim_res is not None and sim_res.output is not None:
                    pert_fluxes = sim_res.output.surface_fluxes
                    for col_idx, col_name in enumerate(columns):
                        if col_name in pert_fluxes:
                            fluxes_perturbed[row_idx, col_idx] = pert_fluxes[col_name]

            drc_matrix = drc(
                rate_base=base_fluxes,
                rate_perturbed=fluxes_perturbed,
                relative_parameter_perturbation=relative_perturbation
            )

            for row_idx, reaction_eq in enumerate(surfprobe_reaction_equations):
                row_label = (
                    f"{surface_name}: {reaction_eq}"
                    if include_surface_prefix
                    else reaction_eq
                )
                for col_idx, col_name in enumerate(columns):
                    combined_drc[col_name][row_label] = float(drc_matrix[row_idx, col_idx])

            # cleanup
            if cleanup:
                for surfprobe in surfprobe_instances:
                    surfprobe.cleanup()

        return combined_drc

    def thermodynamic_drc(self, mode: Literal["adsorbates","all"] = "adsorbates", absolute_perturbation: float = _DELTA_H, run_driver_args: RunDriverArgs | None = None, cleanup: bool = True) -> dict[str, dict[str, float]]:
        # Run baseline simulation once (or inside the loop if self varies per surface)
        base_sim_result = self.run(**run_driver_args if run_driver_args else {})
        if not base_sim_result.success:
            raise ValueError("Base simulation failed, cannot compute thermodynamic DRC.")

        tdrc_temperature = float(self.parameters["T"])

        base_sim_result: dict[str, float] = base_sim_result.output.surface_fluxes
        base_fluxes = np.array(list(base_sim_result.values()))
        columns = list(base_sim_result.keys())

        # {target_rate_name: {reaction_equation: drc_value}} , i.e. {"rate_CO": {"CO(s)" : 0.95}}
        combined_drc: dict[str, dict[str, float]] = {col_name: {} for col_name in columns}
        # For multiple surface, the species names will get the prefix of the surface name, e.g., "Pd:NO(s)" and "Pt:NO(s)"
        include_surface_prefix = len(self.surface) > 1

        # Generate perturbed mechanisms by perturbing the formation enthalpy of each adsorbate species
        for surface_name, base_mechanism in self.surface.items():
            # Generate perturbed mechanisms (either based on individual reaction or reaction pairs)
            perturbed_mechanisms = perturb_thermo_parameters(
                mechanism=base_mechanism,
                mode=mode,
                absolute_perturbation=absolute_perturbation,
                temperature=tdrc_temperature
            )

            surfprobe_species_names: list[str] = []
            surfprobe_instances: list[Surfprobe] = []

            for species_name, perturbed_mechanism in perturbed_mechanisms.items():
                # Create a new Surfprobe instance with the perturbed mechanism
                surfprobe = deepcopy(self)
                surfprobe.species_database = perturbed_mechanism.species_database
                surfprobe.surface[surface_name] = perturbed_mechanism
                # Keep track of the reaction equation and the corresponding Surfprobe instance (indexes will match)
                surfprobe_species_names.append(species_name)
                surfprobe_instances.append(surfprobe)

            sim_results: list[SimulationResult[SurfprobeOutput] | None] = run_multiple(surfprobe_instances, run_driver_args=run_driver_args)

            # Build data structures for tdrc() call
            n_pert = len(surfprobe_instances)
            n_cols = len(columns)
            fluxes_perturbed = np.full((n_pert, n_cols), np.nan, dtype=np.float64)

            # Parse simulation results and fill rate_perturbed array
            for row_idx, sim_res in enumerate(sim_results):
                if sim_res is not None and sim_res.output is not None:
                    pert_fluxes = sim_res.output.surface_fluxes
                    for col_idx, col_name in enumerate(columns):
                        if col_name in pert_fluxes:
                            fluxes_perturbed[row_idx, col_idx] = pert_fluxes[col_name]

            tdrc_matrix = tdrc(
                rate_base=base_fluxes,
                rate_perturbed=fluxes_perturbed,
                delta_h=absolute_perturbation,
                temperature=tdrc_temperature
            )

            for row_idx, species_name in enumerate(surfprobe_species_names):
                row_label = (
                    f"{surface_name}: {species_name}"
                    if include_surface_prefix
                    else species_name
                )
                for col_idx, col_name in enumerate(columns):
                    combined_drc[col_name][row_label] = float(tdrc_matrix[row_idx, col_idx])

            if cleanup:
                for surfprobe in surfprobe_instances:
                    surfprobe.cleanup()

        return combined_drc

    def reaction_order(
        self,
        carrier_gas: str,
        relative_perturbation: float = _REACTION_ORDER_RELATIVE_PERTURBATION,
        run_driver_args: RunDriverArgs | None = None,
        cleanup: bool = True,
    ) -> dict[str, dict[str, float]]:
        """Apparent reaction orders by perturbing mole fractions against a carrier gas.

        Scales each target species mole fraction by ``relative_perturbation`` while
        compensating with ``carrier_gas`` at fixed total pressure, then evaluates
        ``n_i ≈ ((r+ - r) / r) / δ`` on surface fluxes.

        Species with non-positive mole fraction are not perturbed; their orders are
        reported as ``nan``. The carrier gas is excluded from the result.
        """
        if "molefracs" not in self.parameters:
            raise ValueError(
                "reaction_order requires parameters['molefracs']; "
                "massfracs-based Surfprobe inputs are not supported."
            )

        base_sim_result = self.run(**run_driver_args if run_driver_args else {})
        if not base_sim_result.success:
            raise ValueError("Base simulation failed, cannot compute reaction orders.")

        base_fluxes_dict: dict[str, float] = base_sim_result.output.surface_fluxes
        base_fluxes = np.array(list(base_fluxes_dict.values()), dtype=np.float64)
        columns = list(base_fluxes_dict.keys())

        base_molefracs = validate_and_parse_unity_fraction(
            dict(self.parameters["molefracs"])
        )
        perturbed_molefracs = perturb_molefracs_with_carrier(
            molefracs=base_molefracs,
            carrier_gas=carrier_gas,
            relative_perturbation=relative_perturbation,
        )
        if not perturbed_molefracs:
            raise ValueError(
                "No target species available for reaction-order perturbations "
                f"(carrier_gas={carrier_gas!r})."
            )

        species_names = list(perturbed_molefracs.keys())
        surfprobe_instances: list[Surfprobe] = []
        for target_name in species_names:
            surfprobe = deepcopy(self)
            surfprobe.parameters = dict(surfprobe.parameters)
            surfprobe.parameters["molefracs"] = perturbed_molefracs[target_name]
            surfprobe_instances.append(surfprobe)

        sim_results: list[SimulationResult[SurfprobeOutput] | None] = run_multiple(
            surfprobe_instances, run_driver_args=run_driver_args
        )

        n_pert = len(surfprobe_instances)
        n_cols = len(columns)
        fluxes_perturbed = np.full((n_pert, n_cols), np.nan, dtype=np.float64)
        for row_idx, sim_res in enumerate(sim_results):
            if sim_res is not None and sim_res.output is not None:
                pert_fluxes = sim_res.output.surface_fluxes
                for col_idx, col_name in enumerate(columns):
                    if col_name in pert_fluxes:
                        fluxes_perturbed[row_idx, col_idx] = pert_fluxes[col_name]

        order_matrix = compute_reaction_order(
            rate_base=base_fluxes,
            rate_perturbed=fluxes_perturbed,
            relative_pressure_perturbation=relative_perturbation,
        )

        combined: dict[str, dict[str, float]] = {col_name: {} for col_name in columns}
        for row_idx, species_name in enumerate(species_names):
            for col_idx, col_name in enumerate(columns):
                combined[col_name][species_name] = float(order_matrix[row_idx, col_idx])

        # Zero (or non-positive) mole fractions are not perturbed; report NaN.
        for col_name in columns:
            for species_name in base_molefracs:
                if species_name == carrier_gas:
                    continue
                if species_name not in combined[col_name]:
                    combined[col_name][species_name] = float("nan")

        if cleanup:
            for surfprobe in surfprobe_instances:
                surfprobe.cleanup()

        return combined

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``surfprobe.inp``."""
        params = ensure_default_surface_model(self.parameters, inject=True)
        body = stringify_detchem_node(parameters_to_application_nodes(params))
        content = (
            "{include species.inp}\n"
            + "{include "
            + MECHANISM_FILE_NAME
            + "}\n"
            + body
            + "\n"
        )
        return "surfprobe.inp", content
