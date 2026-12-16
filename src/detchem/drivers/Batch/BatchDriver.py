"""DETCHEMBATCH driver.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete.
Keys that are not valid identifiers (``p/Pa``, ``V/m3``, …) use dict /
``**`` form::

    Batch(
        parameters=BatchParameters(
            **{
                "time": 100.0,
                "V/m3": 1.0,
                "A/m2": 1.0,
                "MOLEFRAC": {"C3H6": 0.996, "CH4": 0.003, "C3H8": 0.001},
                "P_PROFILE": [[0.0, 8000.0], [30.0, 10000.0]],
                "T_PROFILE": [[0.0, 1173.0], [50.0, 1273.0]],
            }
        ),
        species_database=species_db,
    )

Canonical Python field names match SCHEMA primary keys. DETCHEM spaced aliases
are handled at render time if needed.
"""

import numpy as np

from detchem.custom_types import SimulationResult
from detchem.drivers.Batch.BatchOutput import BatchOutput
from detchem.drivers.Batch.BatchParameters import (
    BatchConstQuantity,
    BatchConstQuantityToken,
    BatchOutputParams,
    BatchParameters,
    BatchProfilePoint,
    BatchSensitivity,
)
from detchem.drivers.Batch.render_batch import (
    ensure_default_batch_output,
    parameters_to_application_nodes,
)
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver, RunDriverArgs
from detchem.drivers.Equil import Equil, EquilParameters, EquilResult
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import ChemsurfParams, SurfaceModelParameters
from detchem.drivers.utils.run_multiple import run_multiple
from detchem.lib.detchem_node import stringify_detchem_node

type BatchResult = SimulationResult[BatchOutput]


class Batch(DetchemDriver[BatchParameters, BatchOutput]):
    """Run and post-process DETCHEMBATCH simulations.

    Parameters
    ----------
    parameters:
        TypedDict (or plain dict) describing ``batch.inp`` ``<BATCH>`` content.
        Prefer ``BatchParameters(...)`` / nested TypedDict constructors for
        IDE autocomplete. Keys with ``/`` must be passed via dict literal or
        ``BatchParameters(**{...})``.
    validate_parameters:
        When ``True`` (default), validate ``parameters`` against
        ``BatchParameters``. Set ``False`` to pass custom / unmodeled keys
        through to ``_render_application_file``.
    """

    binary_name = "batch"
    parameters_type = BatchParameters
    output_resources_class = BatchOutput

    def _parse_input_file(self, parameters: str) -> BatchParameters:
        raise NotImplementedError("Parsing batch.inp / simulation dirs is not implemented yet.")

    def _get_resource_definitions(self):
        raise NotImplementedError

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``batch.inp``."""
        # DETCHEMBATCH requires ``<SURFACE-MODEL>`` before ``<BATCH>`` when a
        # surface mechanism is attached
        params = ensure_default_surface_model(
            self.parameters, inject=bool(self.surface)
        )
        params = ensure_default_batch_output(params)
        body = stringify_detchem_node(parameters_to_application_nodes(params))
        content = (
            "{include species.inp}\n"
            + "{include "
            + MECHANISM_FILE_NAME
            + "}\n"
            + body
            + "\n"
        )
        return "batch.inp", content

    def equil(
        self,
        number_of_time_points: int = 100,
        run_driver_args: RunDriverArgs | None = None,
        cleanup: bool = True,
    ):
        batch_result = self.run(**run_driver_args if run_driver_args else {})
        if not batch_result.success:
            raise ValueError("Base simulation did not run successfully")

        mole_fractions = batch_result.output.mole_fractions

        time_nodes = mole_fractions["time"]
        time_positions = np.linspace(time_nodes[0], time_nodes[-1], number_of_time_points)
        nearest_idx = np.abs(time_nodes[:, None] - time_positions[None, :]).argmin(axis=0)
        mole_fractions_sampled = mole_fractions[nearest_idx]

        species_columns = [
            col_name
            for col_name in mole_fractions_sampled.dtype.names
            if col_name.startswith("x")
        ]

        # Map Batch reactor mode to Equil held properties:
        # 1. V_PROFILE + T_PROFILE → const V T
        # 2. P_PROFILE + T_PROFILE → const p T
        # 3. V_PROFILE + CONST_QUANTITY → const H V (Batch H or Q)
        # 4. P_PROFILE + CONST_QUANTITY → const H p (Batch H or Q)
        params = self.parameters
        has_v_profile = "V_PROFILE" in params
        has_p_profile = "P_PROFILE" in params
        has_t_profile = "T_PROFILE" in params
        has_const_quantity = "CONST_QUANTITY" in params

        if has_v_profile == has_p_profile:
            raise ValueError(
                "Batch.equil() requires exactly one of V_PROFILE or P_PROFILE "
                "in parameters"
            )
        if has_t_profile == has_const_quantity:
            raise ValueError(
                "Batch.equil() requires exactly one of T_PROFILE or CONST_QUANTITY "
                "in parameters"
            )

        if has_v_profile and has_t_profile:
            const = ["V", "T"]
        elif has_p_profile and has_t_profile:
            const = ["p", "T"]
        elif has_v_profile and has_const_quantity:
            const = ["H", "V"]
        else:
            const = ["H", "p"]

        equil_instances: list[Equil] = []
        for row in mole_fractions_sampled:
            equil_params: EquilParameters = {
                "species": [col_name[1:] for col_name in species_columns],
                "const": const,
                "T": float(row["T"]),
                "molefracs": {
                    spec_name[1:]: float(row[spec_name]) for spec_name in species_columns
                },
            }
            if "p" in const:
                equil_params["p"] = float(row["p"])
            if "V" in const:
                equil_params["V"] = float(row["V"])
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
            raise ValueError("All time-point Equil runs failed")

        result = np.full(
            len(mole_fractions_sampled),
            np.nan,
            dtype=[("time", np.float64)] + sample.dtype.descr,
        )
        result["time"] = mole_fractions_sampled["time"]
        for i, r in enumerate(equil_results):
            if r and r.success:
                result[i] = (result["time"][i], *r.output.equil[0].tolist())
            else:
                print(
                    f"Warning: Equil failed at time={result['time'][i]}: "
                    f"{r.error_message if r else None}"
                )

        if cleanup:
            for equil in equil_instances:
                equil.cleanup()
        return result


__all__ = [
    "Batch",
    "BatchConstQuantity",
    "BatchConstQuantityToken",
    "BatchOutput",
    "BatchOutputParams",
    "BatchParameters",
    "BatchProfilePoint",
    "BatchResult",
    "BatchSensitivity",
    "ChemsurfParams",
    "SurfaceModelParameters",
]
