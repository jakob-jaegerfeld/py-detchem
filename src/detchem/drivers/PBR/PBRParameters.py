"""DETCHEMPBR TypedDict parameter schema.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    PBRParameters(
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.025,
            sections=[PBRSection(length=0.05, wall_temp=1200, surf_chem=True)],
            wall=PBRWall(wall_thickness=0.01),
        ),
        initial=PBRInitial(T=500, P=1e5, velocity=0.1, massfracs={"N2": "*"}),
        process=PBRProcess(isothermal=True),
    )

Canonical Python field names use underscores (``wall_temp``, ``gas_chem``, …).
Section ``Fcat/geo`` is ``Fcat_geo`` in Python. DETCHEM aliases are applied at render.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import NotRequired, TypedDict

from detchem.custom_types import UnityFraction
from detchem.drivers.shared.surface_model import SurfaceModelParameters


class PBRSection(TypedDict):
    """Maps to one ``<SECTION>`` under ``<GEOMETRY>``."""

    length: float | str
    wall_temp: NotRequired[float | str]
    ignition_temp: NotRequired[float | str]
    gas_chem: NotRequired[bool]
    surf_chem: NotRequired[bool]
    mechID: NotRequired[int]
    particle_geometry: NotRequired[str]
    Fcat_geo: NotRequired[float | str]
    particle_diameter: NotRequired[float | str]
    particle_length: NotRequired[float | str]
    porosity: NotRequired[float | str]
    particle_therm_conductivity: NotRequired[float | str]
    area_to_volume_ratio: NotRequired[float | str]
    pressure_drop_method: NotRequired[int]
    emissivity: NotRequired[float | str]


class PBRWall(TypedDict):
    """Maps to ``<WALL>`` under ``<GEOMETRY>``."""

    wall_thickness: NotRequired[float | str]
    thermal_conductivity_wall: NotRequired[float | str]
    heat_trans_coeff_outside: NotRequired[float | str]
    overall_heat_trans_coeff: NotRequired[float | str]
    heat_flux: NotRequired[float | str]
    jacket_diameter: NotRequired[float | str]
    wall_nusselt_number_method: NotRequired[int]
    fluid_solid_transfer_cal_method: NotRequired[int]
    radial_solid_cal_method: NotRequired[int]
    radial_fluid_cal_method: NotRequired[int]
    Biot_number_cal_method: NotRequired[int]
    Overall_U_cal_method: NotRequired[int]
    plug_wall_heat_trans_method: NotRequired[int]


class PBRGeometry(TypedDict):
    """Maps to ``<GEOMETRY>``."""

    reactor: NotRequired[str]
    radius: NotRequired[float | str]
    second_dimension: NotRequired[float | str]
    sections: list[PBRSection]
    wall: NotRequired[PBRWall]


class PBRInitial(TypedDict):
    """Maps to ``<INITIAL>``."""

    T: float | str
    velocity: float | str
    P: NotRequired[float | str]
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]


class PBRProcess(TypedDict):
    """Maps to ``<PROCESS>``."""

    isothermal: NotRequired[bool]
    adiabatic: NotRequired[bool]
    mass_transfer: NotRequired[bool]
    cov_relax: NotRequired[float | str]
    pseudo_homogeneous: NotRequired[bool]
    T_solid_balance: NotRequired[bool]
    continuity_eq: NotRequired[bool]
    axial_T_profile: NotRequired[bool]
    shell_side_energy_equation: NotRequired[bool]
    surf_units_mol_m3_sec: NotRequired[bool]
    pressure_drop_eq: NotRequired[bool]
    real_gas: NotRequired[bool]


class PBRSolver(TypedDict):
    """Maps to ``<SOLVER>``."""

    atol: NotRequired[float | str]
    rtol: NotRequired[float | str]
    h: NotRequired[float | str]
    hmax: NotRequired[float | str]
    max_iter: NotRequired[float | str]
    IPos: NotRequired[int]


class PBROutputParams(TypedDict):
    """Maps to ``<OUTPUT>``."""

    fileNr: NotRequired[int]
    dz_out: NotRequired[float | str]
    write_molefractions: NotRequired[bool]
    write_massfractions: NotRequired[bool]
    write_coverages: NotRequired[bool]
    write_concentrations: NotRequired[bool]
    write_transfer_coeff: NotRequired[bool]
    write_flow_number: NotRequired[bool]


type TProfilePoint = list[float]


class PBRParameters(TypedDict):
    """Python model of ``pbr.inp`` application sections."""

    geometry: PBRGeometry
    initial: PBRInitial
    process: NotRequired[PBRProcess]
    t_profile: NotRequired[list[TProfilePoint]]
    solver: NotRequired[PBRSolver]
    output: NotRequired[PBROutputParams]
    surface_model: NotRequired[SurfaceModelParameters]
