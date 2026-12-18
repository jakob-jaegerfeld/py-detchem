"""DETCHEMSURFPROBE TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    SurfprobeParameters(
        surface_model=SurfaceModelParameters(
            Fcatgeo=1,
        ),
        T=1200.0,
        p="1.0d05",
        molefracs={"NO2": 0.1, "N2": 0.9},
        surface=SurfprobeSurface(
            initial={"PT(s)": "*", "O(s)": 0.1},
        ),
    )

Canonical Python field names (``T``, ``p``, ``molefracs``, …). Unit-bearing
DETCHEM members ``T/K`` and ``p/Pa`` are emitted at render time.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import NotRequired, TypedDict

from detchem.custom_types import UnityFraction
from detchem.drivers.shared.surface_model import SurfaceModelParameters


class SurfprobeSurface(TypedDict):
    """Maps to ``<SURFACE>`` under ``<SURFPROBE>`` (optional initial coverages)."""

    initial: NotRequired[UnityFraction]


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
    surface: NotRequired[SurfprobeSurface]
    surface_model: NotRequired[SurfaceModelParameters]
