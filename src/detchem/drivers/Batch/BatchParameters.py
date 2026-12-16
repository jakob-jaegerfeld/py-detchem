"""DETCHEMBATCH TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete.
Keys that are not valid identifiers (``p/Pa``, ``V/m3``, …) use dict /
``**`` form::

    BatchParameters(
        **{
            "time": 100.0,
            "V/m3": 1.0,
            "A/m2": 1.0,
            "MOLEFRAC": {"C3H6": 0.996, "CH4": 0.003, "C3H8": 0.001},
            "P_PROFILE": [[0.0, 8000.0], [30.0, 10000.0]],
            "T_PROFILE": [[0.0, 1173.0], [50.0, 1273.0]],
        }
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

from detchem.custom_types import UnityFraction
from detchem.drivers.shared.surface_model import SurfaceModelParameters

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
