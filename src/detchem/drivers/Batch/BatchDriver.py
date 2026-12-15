"""DETCHEMBATCH driver and TypedDict parameter schema.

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

Canonical Python field names match SCHEMA primary keys (example/underscore
spellings: ``mole_fraction``, ``V_PROFILE``, ``ini_surf``, ``p/Pa``, …).
DETCHEM spaced aliases (``mole fraction``, ``V Profile``, …) are handled at
parse/render time if needed.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``. Keys that are
not valid Python identifiers (``p/Pa``, ``T/K``, …) use TypedDict functional
form.
"""

from typing import Literal, NotRequired, TypedDict

import numpy as np

from detchem.custom_types import SimulationResult, UnityFraction
from detchem.drivers.Batch.render_batch import (
    ensure_default_batch_output,
    parameters_to_application_nodes,
)
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import ChemsurfParams, SurfaceModelParameters
from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath

# Default fileNr=1 → ``batch_*_001.plt`` (matches SCHEMA / examples).
_BATCH_PLT_KWARGS: ParseCSVParams = {
    "delimiter": r"\s+",
    "skiprows": [0, 1],
}


class BatchOutput(OutputResources):
    """Lazy loaders for DETCHEMBATCH ``batch_{n,c,x,y}_001.plt`` files."""

    csv_definitions: dict[str, ParseCSVParams] = {
        "batch_n_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_c_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_x_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_y_001.plt": dict(_BATCH_PLT_KWARGS),
    }

    def _plt(self, key: str) -> IParsedCSV:
        parse_csv_definition: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_definition)

    @property
    def moles(self) -> IParsedCSV:
        return self._plt("batch_n_001.plt")

    @property
    def concentrations(self) -> IParsedCSV:
        return self._plt("batch_c_001.plt")

    @property
    def mole_fractions(self) -> IParsedCSV:
        return self._plt("batch_x_001.plt")

    @property
    def mass_fractions(self) -> IParsedCSV:
        return self._plt("batch_y_001.plt")

    @property
    def conversions(self) -> IParsedCSV:
        """Gas-phase species conversions versus time from moles amounts ``n``.

        Uses absolute moles from ``batch_n``, restricted to gas species listed as
        ``x*`` in ``batch_x`` (surface ``cov*`` columns are excluded)::

            conversion(t) = 1 - n(t) / n(t_0)

        Result columns use bare gas names (``CO``, not ``nCO`` / ``xCO``).
        Reference is the first output row. Species with zero initial moles are
        reported as ``0.0``. Requires both ``moles`` and ``mole_fraction`` outputs.
        """
        moles_output = self.moles
        if moles_output is None:
            raise ValueError("moles CSV not loaded; cannot compute conversion.")

        mole_fractions_output = self.mole_fractions
        if mole_fractions_output is None:
            raise ValueError("mole_fraction CSV not loaded; cannot compute conversion.")

        species_names = [col[1:] for col in mole_fractions_output.dtype.names if col.startswith("x")]
        if not species_names:
            raise ValueError(
                "mole_fraction has no gas-phase x* columns; cannot compute conversion."
            )

        dtype = np.dtype([("time", np.float64)] + [(name, np.float64) for name in species_names])
        result = np.empty(len(moles_output), dtype=dtype)
        # Add time column
        result["time"] = moles_output["time"]

        # Calculate conversion based on total moles
        for name in species_names:
            mole_col = f"n{name}"
            if mole_col not in moles_output.dtype.names:
                raise ValueError(
                    f"moles is missing column {mole_col!r} for gas species {name!r}."
                )
            n = np.asarray(moles_output[mole_col], dtype=float)
            n_0 = float(n[0])
            if n_0 == 0.0:
                result[name] = 0.0
            else:
                result[name] = 1.0 - n / n_0

        return result

    def __repr__(self) -> str:
        return f"BatchOutput(cwd={self._cwd!r})"


type BatchResult = SimulationResult[BatchOutput]

# Profile points: [time_s, value] (pressure Pa, volume m³, or temperature K).
type BatchProfilePoint = list[float]

BatchConstQuantityToken = Literal["H", "Q"]


class BatchOutputParams(TypedDict):
    """Maps to ``<OUTPUT>``.

    Quantity flags default to all-on when ``OUTPUT`` is omitted (see
    ``ensure_default_batch_output``). ``fileNr`` is fixed at ``1`` by the
    driver and is not a user parameter. ``dt_out`` is optional; omit it to
    write every integration step (DETCHEM default).
    """

    mole: NotRequired[bool]
    concentration: NotRequired[bool]
    mole_fraction: NotRequired[bool]
    mass_fraction: NotRequired[bool]
    dt_out: NotRequired[float]
    monitor: NotRequired[int]


# ``T/K`` is not a valid identifier; functional form keeps the SCHEMA primary key.
BatchConstQuantity = TypedDict(
    "BatchConstQuantity",
    {
        "T/K": float,
        "const_quantity": NotRequired[BatchConstQuantityToken],
        "surf_thermdata": NotRequired[bool],
    },
)


# ``d(n_i)/d(lnp_j)`` is not a valid identifier; functional form keeps SCHEMA key.
BatchSensitivity = TypedDict(
    "BatchSensitivity",
    {
        "complete": NotRequired[bool],
        "absolute_sensitivity": NotRequired[bool],
        "relative_sensitivity": NotRequired[bool],
        "d(n_i)/d(lnp_j)": NotRequired[bool],
        "threshold_lnp": NotRequired[float],
    },
)


# Root ``<BATCH>`` members include unit-bearing keys (``p/Pa``, ``V/m3``, ``A/m2``).
# ``surface_model`` is rendered as a sibling ``<SURFACE-MODEL>`` block (not inside BATCH).
BatchParameters = TypedDict(
    "BatchParameters",
    {
        "time": float,
        "solver_id": NotRequired[int],
        "p/Pa": NotRequired[float],
        "V/m3": NotRequired[float],
        "A/m2": NotRequired[float],
        "ini_surf": NotRequired[bool],
        "cov_relax": NotRequired[float],
        "atol": NotRequired[float],
        "rtol": NotRequired[float],
        "h": NotRequired[float],
        "hmax": NotRequired[float],
        "daesol_ESW": NotRequired[float],
        "daesol_ETA": NotRequired[float],
        "MOLEFRAC": NotRequired[UnityFraction],
        "MASSFRAC": NotRequired[UnityFraction],
        "COVERAGE": NotRequired[UnityFraction],
        "V_PROFILE": NotRequired[list[BatchProfilePoint]],
        "P_PROFILE": NotRequired[list[BatchProfilePoint]],
        "T_PROFILE": NotRequired[list[BatchProfilePoint]],
        "CONST_QUANTITY": NotRequired[BatchConstQuantity],
        "OUTPUT": NotRequired[BatchOutputParams],
        "SENSITIVITY": NotRequired[BatchSensitivity],
        "surface_model": NotRequired[SurfaceModelParameters],
    },
)
BatchParameters.__doc__ = """Python model of ``batch.inp`` ``<BATCH>`` content.

Nested keys mirror DETCHEMBATCH tags/members from SCHEMA. Omit optional
fields to let the renderer skip them (DETCHEM defaults apply).

Mutual exclusions / constraints (reactor modes):

- Pressure vs volume: provide either ``P_PROFILE`` **or** ``V_PROFILE``, not
  both. Use initial ``V/m3`` with ``P_PROFILE``; use initial ``p/Pa`` with
  ``V_PROFILE``. Do not set an initial value for the same quantity as a user
  profile (``p``, ``V``, or ``T``).
- Temperature: provide either ``T_PROFILE`` **or** ``CONST_QUANTITY``, not
  both for the same run.
- Composition: provide ``MOLEFRAC`` **or** ``MASSFRAC``, not both in practice.
"""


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
