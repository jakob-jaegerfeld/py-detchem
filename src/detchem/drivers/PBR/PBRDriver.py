"""DETCHEMPBR driver.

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

Canonical Python field names match SCHEMA primary keys. DETCHEM spaced aliases
are handled at render time if needed.
"""

from typing import Literal

import numpy as np

from detchem.custom_types import SimulationResult
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver, RunDriverArgs
from detchem.drivers.Equil import Equil, EquilParameters, EquilResult
from detchem.drivers.PBR.PBROutput import PBROutput
from detchem.drivers.PBR.PBRParameters import (
    PBRGeometry,
    PBRInitial,
    PBROutputParams,
    PBRParameters,
    PBRProcess,
    PBRSection,
    PBRSolver,
    PBRWall,
    TProfilePoint,
)
from detchem.drivers.PBR.render_pbr import parameters_to_application_nodes
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import (
    ChemsurfParams,
    SurfaceModelParameters,
)
from detchem.drivers.utils.run_multiple import run_multiple
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.sensitivities.degree_of_rate_control import (
    _DELTA_H,
    _RELATIVE_PERTURBATION,
)
from detchem.sensitivities.reaction_order import (
    _RELATIVE_PERTURBATION as _REACTION_ORDER_RELATIVE_PERTURBATION,
)

type PBRResult = SimulationResult[PBROutput]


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

    def _local_surfprobe_drc(
        self,
        kind: Literal["kinetic", "thermodynamic"],
        number_of_axial_positions: int,
        run_driver_args: RunDriverArgs | None = None,
        relative_perturbation: float = _RELATIVE_PERTURBATION,
        mode: Literal["adsorbates", "all"] = "adsorbates",
        absolute_perturbation: float = _DELTA_H,
    ) -> dict[str, dict[str, np.ndarray]]:
        """Local kinetic/thermodynamic DRC along the bed via Surfprobe.

        Samples gas from ``molefracs`` and surface coverages from ``coverages``
        (requires ``output.write_coverages=True``).
        """
        pbr_result = self.run(**run_driver_args if run_driver_args else {})
        if not pbr_result.success:
            raise ValueError("Base simulation did not run successfully")

        molefracs = pbr_result.output.molefracs
        try:
            coverages = pbr_result.output.coverages
        except (FileNotFoundError, OSError) as exc:
            raise ValueError(
                "coverages output is required for local Surfprobe sensitivities; "
                "set output.write_coverages=True"
            ) from exc

        z_nodes = molefracs["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        axial_nodes = molefracs[nearest_idx]
        coverage_nodes = coverages[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        species_columns = [
            col_name for col_name in axial_nodes.dtype.names if col_name.startswith("X")
        ]
        surface_cols = [
            col
            for col in coverage_nodes.dtype.names
            if col in self.species_database.species
            and self.species_database.species.get(col).phase != "G"
        ]
        rate_rows: dict[str, list[dict[str, float]]] = {}

        for node, cov_node in zip(axial_nodes, coverage_nodes, strict=True):
            surfprobe_params: SurfprobeParameters = {
                "p": float(node["P"]),
                "molefracs": {
                    spec_name[1:]: float(node[spec_name]) for spec_name in species_columns
                },
                "T": float(node["T_surface"]),
                "surface": {
                    "initial": {
                        spec: float(cov_node[spec]) for spec in surface_cols
                    }
                },
            }
            if "surface_model" in self.parameters:
                surfprobe_params["surface_model"] = self.parameters["surface_model"]
            surfprobe = Surfprobe(
                parameters=surfprobe_params,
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
        """Local apparent reaction orders along the bed via Surfprobe.

        Runs the PBR once, samples gas from ``molefracs`` and surface coverages
        from ``coverages`` (requires ``output.write_coverages=True``), and at
        each axial station evaluates :meth:`Surfprobe.reaction_order` with
        ``carrier_gas`` as the diluent for mole-fraction exchange at fixed total
        pressure.
        """
        pbr_result = self.run(**run_driver_args if run_driver_args else {})
        if not pbr_result.success:
            raise ValueError("Base simulation did not run successfully")

        molefracs = pbr_result.output.molefracs
        try:
            coverages = pbr_result.output.coverages
        except (FileNotFoundError, OSError) as exc:
            raise ValueError(
                "coverages output is required for local Surfprobe sensitivities; "
                "set output.write_coverages=True"
            ) from exc

        z_nodes = molefracs["z"]
        axial_positions = np.linspace(z_nodes[0], z_nodes[-1], number_of_axial_positions)
        nearest_idx = np.abs(z_nodes[:, None] - axial_positions[None, :]).argmin(axis=0)
        axial_nodes = molefracs[nearest_idx]
        coverage_nodes = coverages[nearest_idx]

        from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters

        species_columns = [
            col_name for col_name in axial_nodes.dtype.names if col_name.startswith("X")
        ]
        surface_cols = [
            col
            for col in coverage_nodes.dtype.names
            if col in self.species_database.species
            and self.species_database.species.get(col).phase != "G"
        ]
        rate_rows: dict[str, list[dict[str, float]]] = {}

        for node, cov_node in zip(axial_nodes, coverage_nodes, strict=True):
            surfprobe_params: SurfprobeParameters = {
                "p": float(node["P"]),
                "molefracs": {
                    spec_name[1:]: float(node[spec_name]) for spec_name in species_columns
                },
                "T": float(node["T_surface"]),
                "surface": {
                    "initial": {
                        spec: float(cov_node[spec]) for spec in surface_cols
                    }
                },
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


__all__ = [
    "ChemsurfParams",
    "PBR",
    "PBRGeometry",
    "PBRInitial",
    "PBROutput",
    "PBROutputParams",
    "PBRParameters",
    "PBRProcess",
    "PBRResult",
    "PBRSection",
    "PBRSolver",
    "PBRWall",
    "SurfaceModelParameters",
    "TProfilePoint",
]
