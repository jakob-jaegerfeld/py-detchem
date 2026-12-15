"""Golden tests: PBRParameters → pbr.inp vs examples/pbr fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.PBR import (
    PBR,
    PBRGeometry,
    PBRInitial,
    PBROutputParams,
    PBRParameters,
    PBRProcess,
    PBRSection,
    PBRSolver,
    SurfaceModelParameters,
    PBRWall,
)

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "pbr"


def _strip_line_comment(line: str) -> str:
    for sep in ("#", "!"):
        if sep in line:
            line = line[: line.index(sep)]
    return line.strip()


def _canon_scalars(text: str) -> str:
    text = re.sub(r'"([^"]*)"', r"\1", text)
    text = re.sub(r"\s*=\s*", "=", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(\d+\.?\d*)[dD]([+-]?\d+)", r"\1e\2", text)
    text = re.sub(r"(?<![\d.])\.(\d+)", r"0.\1", text)

    def _canon_float_token(match: re.Match[str]) -> str:
        return format(float(match.group(0)), ".15g")

    text = re.sub(
        r"(?<![\w./\[])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?(?![\w./\]])",
        _canon_float_token,
        text,
    )
    return text.strip()


def _canon_bare_or_assign(item: str) -> str:
    """Normalize ``SPECIES val`` and ``SPECIES=val`` to the same form."""
    item = item.strip()
    if item.startswith("<"):
        return item
    # Prefer explicit assignment form from fixtures (e.g. CPOX MOLEFRAC).
    m = re.match(r"^([A-Za-z_][\w()/]*)\s*=\s*(.+)$", item)
    if m:
        return _canon_scalars(f"{m.group(1)}={m.group(2).strip()}")
    m = re.match(r"^([A-Za-z_][\w()/]*)\s+(.+)$", item)
    if m:
        name, rest = m.group(1), m.group(2).strip()
        # T-PROFILE / numeric-leading rows stay space-separated.
        if re.match(r"^[-+]?(\d|\.)", name):
            return _canon_scalars(item)
        return _canon_scalars(f"{name}={rest}")
    return _canon_scalars(item)


def _split_top_level_items(body: str) -> list[str]:
    items: list[str] = []
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i].isspace():
            i += 1
        if i >= n:
            break
        if body.startswith("</", i):
            break
        if body[i] == "<":
            close = body.find(">", i)
            if close < 0:
                raise ValueError(f"Unclosed tag open at {i}: {body[i:i+40]!r}")
            tag = body[i + 1 : close].split()[0]
            end_tag = f"</{tag}>"
            end = body.find(end_tag, close)
            if end < 0:
                raise ValueError(f"Missing {end_tag}")
            items.append(body[i : end + len(end_tag)].strip())
            i = end + len(end_tag)
            continue

        j = i
        while j < n and body[j] not in "\n<":
            j += 1
        chunk = body[i:j].strip()
        if chunk:
            items.append(chunk)
        i = j
    return items


def _item_sort_key(item: str) -> str:
    item = item.strip()
    if item.startswith("<"):
        close = item.find(">")
        return item[1:close].split()[0].upper()
    if "=" in item:
        return item.split("=", 1)[0].strip().lower()
    return item.lower()


def _canonicalize_tag_block(block: str) -> str:
    block = block.strip()
    open_end = block.find(">")
    close_start = block.rfind("</")
    if open_end < 0 or close_start < 0:
        return _canon_bare_or_assign(block)

    open_attrs = block[1:open_end].strip()
    tag = open_attrs.split()[0]
    inner = block[open_end + 1 : close_start]
    children = _split_top_level_items(inner)
    canon_children = sorted(
        (_canonicalize_item(child) for child in children),
        key=_item_sort_key,
    )
    joined = " ".join(c for c in canon_children if c)
    return _canon_scalars(f"<{open_attrs}> {joined} </{tag}>")


def _canonicalize_item(item: str) -> str:
    item = item.strip()
    if item.startswith("<"):
        return _canonicalize_tag_block(item)
    return _canon_bare_or_assign(item)


def _extract_application_blocks(text: str) -> str:
    cleaned: list[str] = []
    for line in text.splitlines():
        line = _strip_line_comment(line)
        if not line:
            continue
        if line.startswith("{include"):
            continue
        cleaned.append(line)

    text = "\n".join(cleaned)
    blocks: list[str] = []
    for pattern in (
        r"<SURFACE-MODEL\b[^>]*>.*?</SURFACE-MODEL>",
        r"<PBR\b[^>]*>.*?</PBR>",
    ):
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            blocks.append(_canonicalize_tag_block(match.group(0)))
    return " ".join(blocks)


def _normalize_pbr_inp(text: str) -> str:
    return _extract_application_blocks(text)


def _render(parameters: PBRParameters) -> str:
    driver = PBR(
        parameters=parameters,
        surface=None,
        species_database=MagicMock(),
        validate_parameters=True,
    )
    name, content = driver._render_application_file()
    assert name == "pbr.inp"
    assert content.startswith("{include species.inp}\n")
    return content


def _assert_matches_fixture(parameters: PBRParameters, fixture: Path) -> None:
    rendered = _normalize_pbr_inp(_render(parameters))
    expected = _normalize_pbr_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected, f"Mismatch for {fixture}\n--- rendered ---\n{rendered}\n--- expected ---\n{expected}"


def test_CPOX_golden() -> None:
    params = PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 1.0},
            Fcatgeo=5.64,
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.01265,
            sections=[
                PBRSection(
                    length=0.5,
                    wall_temp=975,
                    particle_geometry="spherical",
                    particle_diameter=0.01271,
                    particle_length=0.01271,
                    porosity=0.632,
                    particle_therm_conductivity=1,
                    gas_chem=False,
                    surf_chem=True,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.02,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
            ),
        ),
        initial=PBRInitial(
            T=850,
            P=101325,
            velocity=3.46,
            molefracs={"CH4": 0.0799, "O2": 0.0799, "N2": "*"},
        ),
        process=PBRProcess(
            isothermal=True,
            adiabatic=False,
            mass_transfer=False,
            pseudo_homogeneous=False,
            T_solid_balance=False,
            shell_side_energy_equation=False,
        ),
        solver=PBRSolver(h=1e-10, atol=1e-07, rtol=1e-06, IPos=1),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
            write_coverages=True,
        ),
    )
    _assert_matches_fixture(params, _EXAMPLES / "CPOX" / "pbr.inp")


def test_CPOX_mechID_golden() -> None:
    section_common = dict(
        wall_temp=973,
        particle_geometry="spherical",
        particle_diameter=0.01271,
        particle_length=0.01271,
        porosity=0.632,
        particle_therm_conductivity=1,
        area_to_volume_ratio=173.7,
        gas_chem=False,
        surf_chem=True,
        Fcat_geo=5.64,
    )
    params = PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-40, "rTol": 1.0e-7, "aTol": 1.0e-22, "time": 1.0},
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.01265,
            sections=[
                PBRSection(length=0.25, mechID=1, **section_common),
                PBRSection(length=0.25, mechID=2, **section_common),
            ],
            wall=PBRWall(
                wall_thickness=0,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
                radial_solid_cal_method=2,
                radial_fluid_cal_method=2,
                Biot_number_cal_method=3,
                wall_nusselt_number_method=3,
            ),
        ),
        initial=PBRInitial(
            T=973,
            P=101325,
            velocity=5.0,
            massfracs={"CH4": 0.0799, "O2": 0.0799, "N2": "*"},
        ),
        process=PBRProcess(
            isothermal=False,
            adiabatic=False,
            mass_transfer=False,
            pseudo_homogeneous=False,
            T_solid_balance=False,
            shell_side_energy_equation=False,
        ),
        solver=PBRSolver(h=1e-10, atol=1e-07, rtol=1e-06, IPos=1),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
            write_transfer_coeff=False,
        ),
    )
    _assert_matches_fixture(params, _EXAMPLES / "CPOX-mechID" / "pbr.inp")


def test_DRM_golden() -> None:
    params = PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-40, "rTol": 1.0e-7, "aTol": 1.0e-22, "time": 1.0},
            Fcatgeo=90.0,
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.01265,
            sections=[
                PBRSection(
                    length=0.5,
                    wall_temp=973,
                    particle_geometry="spherical",
                    particle_diameter=0.01271,
                    particle_length=0.01271,
                    porosity=0.632,
                    particle_therm_conductivity=12.6,
                    area_to_volume_ratio=173.7,
                    gas_chem=False,
                    surf_chem=True,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.02,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
                radial_solid_cal_method=2,
                radial_fluid_cal_method=2,
                Biot_number_cal_method=3,
            ),
        ),
        initial=PBRInitial(
            T=973,
            P=101325,
            velocity=0.5,
            massfracs={"CH4": 0.25, "CO2": "*"},
        ),
        process=PBRProcess(
            isothermal=False,
            adiabatic=False,
            mass_transfer=False,
            pseudo_homogeneous=False,
            T_solid_balance=False,
            shell_side_energy_equation=False,
        ),
        solver=PBRSolver(h=1e-10, atol=1e-07, rtol=1e-06),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
        ),
    )
    _assert_matches_fixture(params, _EXAMPLES / "DRM" / "pbr.inp")


def test_NO_O2_sg_golden() -> None:
    params = PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 10.0},
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.025,
            sections=[
                PBRSection(
                    length=0.05,
                    wall_temp=1200,
                    particle_geometry="spherical",
                    particle_diameter=3.79e-03,
                    porosity=0.37,
                    particle_therm_conductivity=0.3,
                    area_to_volume_ratio=400,
                    gas_chem=True,
                    surf_chem=True,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.01,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
            ),
        ),
        initial=PBRInitial(
            T=500,
            P=1.0e5,
            velocity=0.1,
            massfracs={"NO2": 0.1, "N2": "*"},
        ),
        process=PBRProcess(
            isothermal=True,
            adiabatic=False,
            mass_transfer=False,
            axial_T_profile=True,
        ),
        t_profile=[
            [0.01, 1200],
            [0.02, 1300],
            [0.03, 1400],
            [0.04, 1500],
            [0.05, 1600],
        ],
        solver=PBRSolver(h=1e-20, atol=1e-8, rtol=1e-8),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=False,
            write_coverages=False,
        ),
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-sg" / "pbr.inp")


def test_chen_gasphase_golden() -> None:
    params = PBRParameters(
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.02,
            sections=[
                PBRSection(
                    length=7,
                    wall_temp=504.35,
                    particle_geometry="cylindrical",
                    particle_diameter=0.0054,
                    particle_length=0.0052,
                    porosity=0.285,
                    particle_therm_conductivity=2,
                    area_to_volume_ratio=200,
                    gas_chem=True,
                    surf_chem=False,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.004,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
            ),
        ),
        initial=PBRInitial(
            T=498.15,
            P=69.7e5,
            velocity=0.508,
            massfracs={
                "CO": 0.18728,
                "CO2": 0.41346,
                "H2": 0.16735,
                "H2O": 0.00190,
                "CH3OH": 0.01321,
                "CH4": 0.07564,
                "C2H5OH": 1.0474e-05,
                "C2H4O2": 0.00022,
                "N2": "*",
            },
        ),
        process=PBRProcess(
            isothermal=False,
            adiabatic=False,
            mass_transfer=False,
            pseudo_homogeneous=True,
            T_solid_balance=False,
            shell_side_energy_equation=False,
        ),
        solver=PBRSolver(h=1e-10, atol=1e-10, rtol=1e-08),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
            write_transfer_coeff=True,
        ),
    )
    _assert_matches_fixture(
        params, _EXAMPLES / "pbr-vbf-chen-gasphase-impurities" / "pbr.inp"
    )


def test_chen_surface_golden() -> None:
    params = PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-40, "rTol": 1.0e-7, "aTol": 1.0e-22, "time": 1.0},
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.02,
            sections=[
                PBRSection(
                    length=7,
                    wall_temp=504.35,
                    particle_geometry="cylindrical",
                    particle_diameter=0.0054,
                    particle_length=0.0052,
                    porosity=0.285,
                    particle_therm_conductivity=2,
                    area_to_volume_ratio=400,
                    gas_chem=False,
                    surf_chem=True,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.004,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
                overall_heat_trans_coeff=118.44,
            ),
        ),
        initial=PBRInitial(
            T=498.15,
            P=69.7e5,
            velocity=0.508,
            massfracs={
                "CO": 0.18728,
                "CO2": 0.41346,
                "H2": 0.16735,
                "H2O": 0.00190,
                "CH3OH": 0.01321,
                "CH4": 0.07564,
                "C2H5OH": 1.0474e-05,
                "C2H4O2": 0.00022,
                "N2": "*",
            },
        ),
        process=PBRProcess(
            isothermal=False,
            adiabatic=False,
            mass_transfer=False,
            pseudo_homogeneous=False,
            T_solid_balance=False,
            shell_side_energy_equation=False,
            continuity_eq=True,
        ),
        solver=PBRSolver(h=1e-10, atol=1e-10, rtol=1e-08, IPos=1),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
        ),
    )
    _assert_matches_fixture(
        params, _EXAMPLES / "pbr-vbf-chen-surface-impurities" / "pbr.inp"
    )
