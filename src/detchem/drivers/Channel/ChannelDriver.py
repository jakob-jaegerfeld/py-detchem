"""DETCHEMCHANNEL driver.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    Channel(
        parameters=ChannelParameters(
            basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
            inlet=ChannelInlet(T0=300.0, u0=0.1, molefracs={"N2": "*"}),
            sections=[ChannelSection(wall=ChannelWall(surfchem=True))],
        ),
        surface={"Pt": surface_mech},
    )

Canonical Python field names only (``T0``, ``zmax``, …). DETCHEM aliases such as
``temperature`` / ``length`` are handled at parse/render time if needed.
"""

from copy import deepcopy
from typing import Literal

import numpy as np

from detchem.custom_types import SimulationResult
from detchem.drivers.Channel.ChannelOutput import ChannelOutput
from detchem.drivers.Channel.ChannelParameters import (
    ChannelBasics,
    ChannelInlet,
    ChannelOutputParams,
    ChannelParameters,
    ChannelSection,
    ChannelSolver,
    ChannelTProfile,
    ChannelTolerance,
    ChannelWall,
    InletParameters,
)
from detchem.drivers.Channel.integrate_channel_rates import integrate_channel_rates
from detchem.drivers.Channel.render_channel import (
    ensure_default_channel_params,
    parameters_to_application_nodes,
)
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import (
    ChemsurfParams,
    EffModelParams,
    MixedDiffParams,
    MixedDiffSolver,
    MixedDiffZone,
    RandomPoreParams,
    SurfaceModelParameters,
)
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.drivers.DetchemDriver import RunDriverArgs
from detchem.drivers.Equil import Equil, EquilParameters, EquilResult
from detchem.drivers.utils.run_multiple import run_multiple
from detchem.sensitivities.degree_of_rate_control import (
    _DELTA_H,
    _RELATIVE_PERTURBATION,
    drc,
    perturb_kinetic_parameters,
)
from detchem.sensitivities.reaction_order import (
    _RELATIVE_PERTURBATION as _REACTION_ORDER_RELATIVE_PERTURBATION,
)
from detchem.utils.reaction_path_diagram import (
    reaction_path_diagram as build_reaction_path_diagram,
)
from detchem.utils.validate_and_parse_unity_fraction import (
    validate_and_parse_unity_fraction,
)

type ChannelResult = SimulationResult[ChannelOutput]


class Channel(DetchemDriver[ChannelParameters, ChannelOutput]):
    """Run and post-process DETCHEMCHANNEL simulations.

    Parameters
    ----------
    parameters:
        TypedDict (or plain dict) describing ``channel.inp`` sections.
        Prefer ``ChannelParameters(...)`` / nested TypedDict constructors for
        IDE autocomplete.
    surface:
        Surface mechanism(s). Pass a single ``SurfaceMechanism`` or a mapping
        from mechanism name (as used in ``WALL.mechanism``) to mechanism.
    gasphase:
        Optional gas-phase mechanism.
    validate_parameters:
        When ``True`` (default), validate ``parameters`` against
        ``ChannelParameters``. Set ``False`` to pass custom / unmodeled keys
        through to ``_render_application_file``.
    """

    binary_name = "channel"
    parameters_type = ChannelParameters
    output_resources_class = ChannelOutput

    def _parse_input_file(self, parameters: str) -> ChannelParameters:
        raise NotImplementedError("Parsing channel.inp / simulation dirs is not implemented yet.")

    def _get_resource_definitions(self):
        raise NotImplementedError

    def additional_validation_during_render(self) -> None:
        """Extra checks before writing channel.inp. Raise ValueError on failure.

        Add further render-time validations in this method as needed.
        """
        available = set(self.surface.keys())
        for i, section in enumerate(self.parameters.get("sections", [])):
            for wall_key in ("wall", "inwall"):
                wall = section.get(wall_key) or {}
                name = wall.get("mechanism")
                if name is None:
                    continue
                if name not in available:
                    raise ValueError(
                        f"sections[{i}].{wall_key}.mechanism={name!r} "
                        f"not in surface mechanisms {sorted(available)}"
                    )

    def _local_surfprobe_drc(
        self,
        kind: Literal["kinetic", "thermodynamic"],
        number_of_axial_positions: int,
        run_driver_args: RunDriverArgs | None = None,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        mode: Literal["adsorbates", "all"] = "adsorbates",
        absolute_perturbation: float = _DELTA_H,
    ) -> dict[str, dict[str, np.ndarray]]:
        channel_result = self.run(**run_driver_args if run_driver_args else {})
        if not channel_result.success:
            raise ValueError("Base simulation did not run successfully")

        # outs hold both the gas phase mole fractions and the surface coverage we need for the surfprobe runs
        try:
            outs = channel_result.output.outs
        except (FileNotFoundError, OSError) as exc:
            raise ValueError(
                "outs output is required for local Surfprobe sensitivities; "
                "set output.outs=True"
            ) from exc

        z_wall = outs["z"]
        axial_positions = np.linspace(z_wall[0], z_wall[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_wall[:, None] - axial_positions[None, :]).argmin(axis=0)
        wall_nodes = outs[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        gas_phase_mole_fracs_columns = [
            col_name for col_name in wall_nodes.dtype.names
            if col_name.startswith("X")
               and col_name[1:] in self.species_database.species
               and self.species_database.species.get(col_name[1:]).phase != "S"
        ]
        surface_species_coverages_columns = [
            col_name for col_name in wall_nodes.dtype.names
            if col_name in self.species_database.species
               and self.species_database.species.get(col_name).phase != "G"
        ]

        rate_rows: dict[str, list[dict[str, float]]] = {}
        for node in wall_nodes:
            surfprobe = Surfprobe(
                parameters=SurfprobeParameters(
                    surface_model=self.parameters["surface_model"],
                    p=self.parameters["inlet"].get("p", 1e5),  # Pa
                    molefracs={
                        spec_name[1:]: node[spec_name] for spec_name in gas_phase_mole_fracs_columns
                    },
                    T=node["T"],
                    surface={"initial": {surface_species:float(node[surface_species]) for surface_species in surface_species_coverages_columns}},
                ),
                species_database=self.species_database,
                surface=self.surface,
            )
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

    def local_kinetic_drc(
        self,
        number_of_axial_positions: int = 100,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        return self._local_surfprobe_drc(
            "kinetic",
            number_of_axial_positions,
            run_driver_args=run_driver_args,
            relative_perturbation=relative_perturbation,
        )

    def local_thermodynamic_drc(
        self,
        number_of_axial_positions: int = 100,
        mode: Literal["adsorbates", "all"] = "adsorbates",
        absolute_perturbation: float = _DELTA_H,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        return self._local_surfprobe_drc(
            "thermodynamic",
            number_of_axial_positions,
            run_driver_args=run_driver_args,
            mode=mode,
            absolute_perturbation=absolute_perturbation,
        )

    def local_reaction_order(
        self,
        carrier_gas: str,
        number_of_axial_positions: int = 100,
        relative_perturbation: float = _REACTION_ORDER_RELATIVE_PERTURBATION,
        run_driver_args: RunDriverArgs | None = None,
    ) -> dict[str, dict[str, np.ndarray]]:
        """Local apparent reaction orders along the channel wall via Surfprobe.

        Runs the channel once, samples wall gas and surface coverages from
        ``outs`` (requires ``output.outs=True``), and at each axial station
        evaluates :meth:`Surfprobe.reaction_order` with ``carrier_gas`` as the
        diluent for mole-fraction exchange at fixed total pressure.
        """
        channel_result = self.run(**run_driver_args if run_driver_args else {})
        if not channel_result.success:
            raise ValueError("Base simulation did not run successfully")

        # outs hold both the gas phase mole fractions and the surface coverage
        try:
            outs = channel_result.output.outs
        except (FileNotFoundError, OSError) as exc:
            raise ValueError(
                "outs output is required for local Surfprobe sensitivities; "
                "set output.outs=True"
            ) from exc

        z_wall = outs["z"]
        axial_positions = np.linspace(z_wall[0], z_wall[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_wall[:, None] - axial_positions[None, :]).argmin(axis=0)
        wall_nodes = outs[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        gas_phase_mole_fracs_columns = [
            col_name
            for col_name in wall_nodes.dtype.names
            if col_name.startswith("X")
            and col_name[1:] in self.species_database.species
            and self.species_database.species.get(col_name[1:]).phase != "S"
        ]
        surface_species_coverages_columns = [
            col_name
            for col_name in wall_nodes.dtype.names
            if col_name in self.species_database.species
            and self.species_database.species.get(col_name).phase != "G"
        ]

        rate_rows: dict[str, list[dict[str, float]]] = {}
        for node in wall_nodes:
            surfprobe = Surfprobe(
                parameters=SurfprobeParameters(
                    surface_model=self.parameters["surface_model"],
                    p=self.parameters["inlet"].get("p", 1e5),  # Pa
                    molefracs={
                        spec_name[1:]: node[spec_name]
                        for spec_name in gas_phase_mole_fracs_columns
                    },
                    T=node["T"],
                    surface={
                        "initial": {
                            surface_species: float(node[surface_species])
                            for surface_species in surface_species_coverages_columns
                        }
                    },
                ),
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

    def integrated_kinetic_drc(
        self,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        number_of_axial_positions: int | None = None,
        run_driver_args: RunDriverArgs | None = None,
        cleanup: bool = True,
    ) -> dict[str, dict[str, np.ndarray]]:
        """Integrated kinetic DRC using the mole-fraction change ``Xin − X(z)``.

        Reruns the full channel for each forward-reaction kinetic perturbation
        (``perturb_kinetic_parameters``), so gas-phase feedback is included.
        Observable keys are gas species names from ``outflux`` (without the ``X``
        prefix). Return shape matches :meth:`local_kinetic_drc`:
        ``{species: {"z": array, reaction_eq: array, ...}}``.
        """
        # Run base + one channel per forward-reaction kinetic perturbation
        base_result = self.run(**(run_driver_args or {}))
        if not base_result.success:
            raise ValueError("Base simulation failed, cannot compute integrated kinetic DRC.")

        include_surface_prefix = len(self.surface) > 1
        reaction_labels: list[str] = []
        channel_instances: list[Channel] = []

        for surface_name, base_mechanism in self.surface.items():
            perturbed_mechanisms = perturb_kinetic_parameters(
                base_mechanism, relative_perturbation=relative_perturbation
            )
            for reaction_equation, perturbed_mechanism in perturbed_mechanisms.items():
                channel = deepcopy(self)
                channel.reset()
                channel.surface[surface_name] = perturbed_mechanism
                row_label = (
                    f"{surface_name}: {reaction_equation}"
                    if include_surface_prefix
                    else reaction_equation
                )
                reaction_labels.append(row_label)
                channel_instances.append(channel)

        sim_results = run_multiple(channel_instances, run_driver_args=run_driver_args)

        # Evaluate simulation results to compute drc
        try:
            # Build Xin - X(z) rate profiles on the base axial grid
            inlet_molefracs = validate_and_parse_unity_fraction(
                dict(self.parameters.get("inlet", {}).get("molefracs") or {})
            )

            outflux = base_result.output.outflux
            species_columns = [c for c in outflux.dtype.names if c.startswith("X")]
            if not species_columns:
                raise ValueError("outflux has no species columns for integrated DRC.")

            species_names = [c[1:] for c in species_columns] # drop trailing X
            z_base = np.asarray(outflux["z"], dtype=float)
            rate_base = np.column_stack(
                [
                    float(inlet_molefracs.get(name, 0.0))
                    - np.asarray(outflux[col], dtype=float)
                    for name, col in zip(species_names, species_columns)
                ]
            )

            n_pert = len(reaction_labels)
            n_obs = len(species_names)
            rate_perturbed = np.full((n_pert, len(z_base), n_obs), np.nan, dtype=float)
            for row_idx, sim_res in enumerate(sim_results):
                if sim_res is None or not sim_res.success or sim_res.output is None:
                    continue
                pert_outflux = sim_res.output.outflux
                z_pert = np.asarray(pert_outflux["z"], dtype=float)
                for col_idx, (name, col) in enumerate(
                    zip(species_names, species_columns)
                ):
                    if col not in pert_outflux.dtype.names:
                        continue
                    xin = float(inlet_molefracs.get(name, 0.0))
                    y_pert = xin - np.asarray(pert_outflux[col], dtype=float)
                    rate_perturbed[row_idx, :, col_idx] = np.interp(
                        z_base, z_pert, y_pert
                    )

            # Sample z and evaluate DRC at each axial station
            if number_of_axial_positions is None:
                sample_idx = np.arange(len(z_base))
            else:
                if number_of_axial_positions < 1:
                    raise ValueError("number_of_axial_positions must be >= 1")
                axial_positions = np.linspace(
                    float(z_base[0]), float(z_base[-1]), number_of_axial_positions
                )
                sample_idx = np.abs(
                    z_base[:, None] - axial_positions[None, :]
                ).argmin(axis=0)

            z_sampled = np.asarray(z_base[sample_idx], dtype=float)
            n_z = len(z_sampled)
            result: dict[str, dict[str, np.ndarray]] = {
                name: {"z": z_sampled.copy()} for name in species_names
            }
            for label in reaction_labels:
                for name in species_names:
                    result[name][label] = np.full(n_z, np.nan, dtype=float)

            for out_i, z_i in enumerate(sample_idx):
                drc_matrix = drc(
                    rate_base=rate_base[z_i : z_i + 1, :],
                    rate_perturbed=rate_perturbed[:, z_i, :],
                    relative_parameter_perturbation=relative_perturbation,
                )
                for row_idx, label in enumerate(reaction_labels):
                    for col_idx, name in enumerate(species_names):
                        result[name][label][out_i] = float(drc_matrix[row_idx, col_idx])
            return result
        finally:
            if cleanup:
                for channel in channel_instances:
                    channel.cleanup()

    def equil(self,number_of_axial_positions: int = 100, run_driver_args: RunDriverArgs | None= None, cleanup: bool = True):
        channel_result = self.run(**run_driver_args if run_driver_args else {})
        if not channel_result.success:
            raise ValueError(f"Base simulation did not run sucessfully")

        outflux = channel_result.output.outflux

        z_nodes = outflux["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        outflux_sampled = outflux[nearest_idx]

        species_columns = [col_name for col_name in outflux_sampled.dtype.names if col_name.startswith("X")]

        # Initialize with np.empty
        result = []
        equil_instances: list[Equil] = []
        for row in outflux_sampled:
            equil_params: EquilParameters = {
                "species": [col_name[1:] for col_name in species_columns], # Remove trailing X from col_name
                "const": ["T", "p"],
                "T": row["T"],  # K
                "molefracs": {spec_name[1:]: row[spec_name] for spec_name in species_columns},
            }
            if "p" in self.parameters["inlet"]:
                # 'p' might be undefined
                equil_params["p"] = self.parameters["inlet"]["p"]

            equil_instances.append(Equil(
                parameters=equil_params,
                species_database=self.species_database,
                surface=self.surface
            ))
        equil_results: list[EquilResult] = run_multiple(equil_instances, run_driver_args=run_driver_args)

        sample = next((r.output.equil for r in equil_results if r and r.success), None)
        if sample is None:
            raise ValueError("All axial Equil runs failed")

        result = np.full(len(outflux_sampled), np.nan, dtype=[("z", np.float64)] + sample.dtype.descr)
        result["z"] = outflux_sampled["z"]
        for i, r in enumerate(equil_results):
            if r and r.success:
                result[i] = (result["z"][i], *r.output.equil[0].tolist())
            else:
                print(f"Warning: Equil failed at z={result['z'][i]}: {r.error_message if r else None}")

        if cleanup:
            for equil in equil_instances:
                equil.cleanup()
        return result

    def reaction_path_diagram(
        self,
        element: str,
        threshold: float | None = 1e-3,
        scale: float | None = None,
        run_driver_args: RunDriverArgs | None = None,
    ) :
        """Run the channel, integrate rates, and build an element flux path diagram.

        Returns a ``graphviz.Digraph``. Callers control display and export
        (notebook output, ``dot.render(...)``, or ``dot.view()``).
        """
        channel_result = self.run(**(run_driver_args or {}))
        if not channel_result.success:
            raise ValueError("Channel simulation did not run successfully")

        # Values needed to compute actual rates
        radius = float(self.parameters["basics"]["rmax"])
        surface_model = self.parameters.get("surface_model") or {}
        surface_fcatgeo = float(surface_model.get("Fcatgeo", 1.0))

        # Get Fcatgeo
        sections = self.parameters.get("sections") or []
        if not sections:
            raise ValueError("Channel parameters have no sections; cannot resolve Fcatgeo.")
        first_section = sections[0]
        wall = first_section.get("wall") or first_section.get("inwall") or {}
        wall_fcatgeo = float(wall.get("Fcatgeo", 1.0))
        effective_fcatgeo = surface_fcatgeo * wall_fcatgeo

        # Get mechanism
        mechanism_name = wall.get("mechanism")
        if mechanism_name is not None:
            if mechanism_name not in self.surface:
                raise ValueError(
                    f"sections[0] wall mechanism={mechanism_name!r} "
                    f"not in surface mechanisms {sorted(self.surface)}"
                )
            mech_db = self.surface[mechanism_name]
        elif len(self.surface) == 1:
            mech_db = next(iter(self.surface.values()))
        else:
            raise ValueError(
                "Cannot resolve surface mechanism for reaction path diagram: "
                "set sections[0].wall.mechanism or provide exactly one surface mechanism."
            )

        integrated = integrate_channel_rates(
            channel_result.output.rates,
            Fcatgeo=effective_fcatgeo,
            radius=radius,
        )
        return build_reaction_path_diagram(
            element=element,
            rates=integrated,
            spec_db=self.species_database,
            mech_db=mech_db,
            threshold=threshold,
            scale=scale,
        )

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``channel.inp``."""
        if self.validate_parameters:
            self.additional_validation_during_render()
        params = ensure_default_surface_model(
            self.parameters,
            inject=bool(self.surface),
        )
        params = ensure_default_channel_params(params)
        body = stringify_detchem_node(parameters_to_application_nodes(params))
        content = "{include species.inp}\n" + "{include " + MECHANISM_FILE_NAME + "}\n" + body + "\n"
        return "channel.inp", content
