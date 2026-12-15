"""DETCHEMCHANNEL TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    ChannelParameters(
        basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
        inlet=ChannelInlet(T0=300.0, u0=0.1, molefracs={"N2": "*"}),
        sections=[ChannelSection(wall=ChannelWall(surfchem=True))],
    )

Canonical Python field names only (``T0``, ``zmax``, …). DETCHEM aliases such as
``temperature`` / ``length`` are handled at parse/render time if needed.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import NotRequired, TypedDict

from detchem.custom_types import UnityFraction
from detchem.drivers.shared.surface_model import SurfaceModelParameters


class ChannelBasics(TypedDict):
    """Maps to ``<BASICS>`` — required geometry/grid settings.

    Numeric fields may be ``float`` or unit-bearing strings (e.g. ``5[cm]``).
    """
    ngrid: int
    zmax: float | str
    rmax: float | str
    title: NotRequired[str]
    planar: NotRequired[bool]
    zmin: NotRequired[float | str]
    rmin: NotRequired[float | str]


class ChannelInlet(TypedDict):
    """Maps to ``<INLET>``."""
    T0: float | str
    u0: float | str
    p: NotRequired[float | str]
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]


class ChannelWall(TypedDict):
    """Maps to ``<WALL>`` / ``<INWALL>``."""
    boundary: NotRequired[bool]
    surfchem: NotRequired[bool]
    adiabatic: NotRequired[bool]
    Fcatgeo: NotRequired[float | str]
    mechanism: NotRequired[str]


class ChannelSection(TypedDict):
    """Maps to one ``<SECTION>`` block."""
    to: NotRequired[float | str]
    gaschem: NotRequired[bool]
    wall: NotRequired[ChannelWall]
    inwall: NotRequired[ChannelWall]


class ChannelSolver(TypedDict):
    """Maps to ``<SOLVER>``."""
    hini: NotRequired[float | str]
    hmin: NotRequired[float | str]
    hmax: NotRequired[float | str]
    chemmax: NotRequired[int]
    p_relax: NotRequired[float | str]
    bulk: NotRequired[str]


class ChannelToleranceVar(TypedDict):
    atol: NotRequired[float]
    rtol: NotRequired[float]


class ChannelTolerance(TypedDict):
    """Maps to ``<TOLERANCE>``."""

    mdot: NotRequired[ChannelToleranceVar]
    pdot: NotRequired[ChannelToleranceVar]
    hdot: NotRequired[ChannelToleranceVar]
    radius: NotRequired[ChannelToleranceVar]
    temperature: NotRequired[ChannelToleranceVar]


class ChannelOutputParams(TypedDict):
    """Maps to ``<OUTPUT>``."""
    outg: NotRequired[bool]
    outs: NotRequired[bool]
    outflux: NotRequired[bool]
    Sherwood: NotRequired[bool]
    summary: NotRequired[bool]
    file: NotRequired[int]
    copy: NotRequired[bool]
    minstep: NotRequired[float | str]
    monitor: NotRequired[int]
    molefrac: NotRequired[bool]
    paraviewOut: NotRequired[bool]


# Temperature profile points: [z_or_index, temperature] or bare temperatures for isotherm.
type TProfilePoint = list[float]
type TProfileIsotherm = list[float]


class ChannelTProfile(TypedDict):
    """Maps to ``<TPROFILE>``.
    Provide at most one of ``discrete``, ``linear``, or ``isotherm``.
    """
    ignite_at: NotRequired[float]
    ignore_below: NotRequired[float]
    adiabatic: NotRequired[bool]
    discrete: NotRequired[list[TProfilePoint]]
    linear: NotRequired[list[TProfilePoint]]
    isotherm: NotRequired[TProfileIsotherm]


class ChannelParameters(TypedDict):
    """Python model of ``channel.inp`` application sections.

    Nested keys mirror DETCHEMCHANNEL tags. Omit optional sections to skip
    those tags, except ``solver`` and ``output``: when omitted (or empty),
    example-aligned defaults are injected at render time.
    """

    Version: NotRequired[str]
    basics: ChannelBasics
    inlet: ChannelInlet
    sections: list[ChannelSection]
    solver: NotRequired[ChannelSolver]
    tolerance: NotRequired[ChannelTolerance]
    output: NotRequired[ChannelOutputParams]
    tprofile: NotRequired[ChannelTProfile]
    surface_model: NotRequired[SurfaceModelParameters]


# Backward-compatible aliases for call-site autocomplete.
InletParameters = ChannelInlet
