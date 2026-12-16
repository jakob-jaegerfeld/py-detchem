"""DETCHEMEQUIL TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    EquilParameters(
        species=["H2", "O2", "OH", "H2O", "H", "O", "H2O2", "CH4", "CO2", "CO", "N2"],
        const=["p", "T"],
        T=1000.0,
        condensed=[EquilCondensed(species="C", density=2260.0)],
        molefracs={"CH4": 0.15, "O2": 0.15, "N2": "*"},
        atol=1.0e-20,
        rtol=1.0e-6,
        Ttol=0.1,
    )

Canonical Python field names only (``T``, ``const``, ``molefracs``, …). DETCHEM
aliases such as ``temperature`` / ``pressure`` / ``TEMPRATURES`` are handled at
parse/render time if needed.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import Literal, NotRequired, TypedDict

from detchem.custom_types import UnityFraction

EquilConstToken = Literal["p", "V", "T", "S", "H"]

# ``from`` is a Python keyword; functional form keeps the DETCHEM range token names.
# Values may be bare floats or unit-bearing strings (e.g. ``100[degC]``).
EquilTRange = TypedDict(
    "EquilTRange",
    {"from": float | str, "to": float | str, "step": float | str},
)


class EquilCondensed(TypedDict):
    """One line in ``<CONDENSED>``: species name and density (kg/m³)."""

    species: str
    density: float | str


class EquilParameters(TypedDict):
    """Python model of ``equil.inp`` ``<EQUIL>`` content.

    Nested keys mirror DETCHEMEQUIL tags/members from SCHEMA. Omit optional
    fields to let the renderer skip them (DETCHEM defaults apply).

    Mutual exclusions / constraints:

    - Temperature: set either a scalar ``T`` (float) **or** a ``<T>`` sweep/list
      as ``T`` = ``EquilTRange`` / ``list[float]`` — one form only (not both a
      scalar and a range/list in the same input).
    - Composition: provide ``molefracs`` **or** ``massfracs``, not both.
    - ``const``: exactly two held properties from ``{p, V, T, S, H}``. Do not
      combine ``T`` and ``H``. Examples use ``p T`` and ``V T``.

    Numeric fields may be ``float`` or unit-bearing strings (e.g. ``1 [L]``,
    ``1013.25[hPa]``) as used in the example corpus.
    """

    species: list[str]
    const: list[EquilConstToken]
    T: NotRequired[float | EquilTRange | list[float]]
    p: NotRequired[float | str]
    V: NotRequired[float | str]
    atol: NotRequired[float | str]
    rtol: NotRequired[float | str]
    Ttol: NotRequired[float | str]
    condensed: NotRequired[list[EquilCondensed]]
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]
