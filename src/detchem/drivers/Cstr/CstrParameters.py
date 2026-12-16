"""DETCHEMCSTR TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    CstrParameters(
        INITIAL=CstrInitial(T=1200.0, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        INLET=CstrInlet(T=1200.0, Vflux=0.01, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        time=100.0,
        **{"p/Pa": 100000.0},
        volume=1.0,
        surface=1.0,
        isothermal=False,
    )

Canonical Python field names match SCHEMA primary keys (``ini_surf``, ``cov_relax``,
``Vflux``, ``p/Pa``, …). DETCHEM spaced aliases are handled at render time if needed.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``. Keys that are
not valid Python identifiers (``p/Pa``, ``dT/s``, …) use TypedDict functional
form on ``CstrParameters``.
"""

from typing import NotRequired, TypedDict

from detchem.custom_types import UnityFraction
from detchem.drivers.shared.surface_model import SurfaceModelParameters


class CstrInitial(TypedDict):
    """Maps to ``<INITIAL>``."""

    T: float | str
    MOLEFRAC: NotRequired[UnityFraction]
    MASSFRAC: NotRequired[UnityFraction]
    COVERAGE: NotRequired[UnityFraction]


class CstrInlet(TypedDict):
    """Maps to ``<INLET>``."""

    T: float | str
    Vflux: float | str
    MOLEFRAC: NotRequired[UnityFraction]
    MASSFRAC: NotRequired[UnityFraction]


class CstrCascadeParams(TypedDict):
    """Maps to ``<CASCADE>`` (tank-in-series)."""

    nsect: int
    aspect: NotRequired[float]
    reset_coverage: NotRequired[bool]


# ``p/Pa``, ``dT/s``, ``dT/min`` are not valid identifiers.
CstrParameters = TypedDict(
    "CstrParameters",
    {
        "INITIAL": CstrInitial,
        "INLET": CstrInlet,
        "time": float | str,
        "p/Pa": NotRequired[float | str],
        "volume": NotRequired[float | str],
        "surface": NotRequired[float | str],
        "isothermal": NotRequired[bool],
        "dT/s": NotRequired[float | str],
        "dT/min": NotRequired[float | str],
        "cov_relax": NotRequired[float | str],
        "ini_surf": NotRequired[bool],
        "thermal_coverage_contribution": NotRequired[bool],
        "fileNr": NotRequired[int],
        "dt_out": NotRequired[float | str],
        "atol": NotRequired[float | str],
        "rtol": NotRequired[float | str],
        "h": NotRequired[float | str],
        "CASCADE": NotRequired[CstrCascadeParams],
        "surface_model": NotRequired[SurfaceModelParameters],
    },
)
