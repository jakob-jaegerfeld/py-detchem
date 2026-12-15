"""Shared ``<SURFACE-MODEL>`` TypedDict schema for Channel, PBR, Surfprobe, …

Canonical Python field names. Nested washcoat tags reuse the same shapes across
drivers; omit keys DETCHEM does not need for a given binary.
"""

from typing import NotRequired, TypedDict


class ChemsurfParams(TypedDict):
    """Maps to ``<CHEMSURF>`` under ``<SURFACE-MODEL>``."""

    time: NotRequired[float | str]
    hini: NotRequired[float | str]
    aTol: NotRequired[float | str]
    rTol: NotRequired[float | str]
    maxIter: NotRequired[float | str | int]
    analytical: NotRequired[bool | str]
    write_file: NotRequired[bool | str]


class RandomPoreZone(TypedDict):
    thickness: float
    ngrid: int


class RandomPorePorosity(TypedDict):
    porosity: float
    diameter: float


class RandomPoreSolver(TypedDict):
    time: NotRequired[float]


class RandomPoreParams(TypedDict):
    zone: RandomPoreZone
    macro: RandomPorePorosity
    micro: RandomPorePorosity
    solver: NotRequired[RandomPoreSolver]


class EffModelParams(TypedDict):
    species: list[str]
    threshold: NotRequired[float]


class MixedDiffZone(TypedDict):
    """Maps to ``<ZONE>`` inside washcoat diffusion tags."""

    ngrid: NotRequired[int]
    aspect: NotRequired[float | str]
    thickness: NotRequired[float | str]


class MixedDiffSolver(TypedDict):
    """Maps to washcoat ``<SOLVER>`` inside diffusion tags."""

    time: NotRequired[float | str]
    hini: NotRequired[float | str]
    rtol: NotRequired[float | str]
    atol: NotRequired[float | str]


class MixedDiffParams(TypedDict):
    """Maps to ``<MIXED_DIFF>`` / ``<MOLECULAR_DIFF>`` / ``<KNUDSEN_DIFF>``."""

    zone: NotRequired[MixedDiffZone]
    porosity: NotRequired[float | str]
    tau: NotRequired[float | str]
    diameter: NotRequired[float | str]
    solver: NotRequired[MixedDiffSolver]


class SurfaceModelParameters(TypedDict):
    """Maps to optional ``<SURFACE-MODEL>`` (outside the application root tag).

    Pick at most one of ``mixed_diff``, ``random_pore``, ``molecular_diff``,
    ``knudsen_diff``. Scalar ``eff_model="NO"`` or ``<EFF_MODEL>`` species list.
    """

    Fcatgeo: NotRequired[float | str]
    chemsurf: NotRequired[ChemsurfParams]
    mixed_diff: NotRequired[MixedDiffParams]
    random_pore: NotRequired[RandomPoreParams]
    molecular_diff: NotRequired[MixedDiffParams]
    knudsen_diff: NotRequired[MixedDiffParams]
    # Scalar form ``eff_model="NO"`` (examples) or ``<EFF_MODEL>`` species list.
    eff_model: NotRequired[EffModelParams | str]
