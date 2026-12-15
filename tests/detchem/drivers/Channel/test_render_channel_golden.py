"""Golden tests: ChannelParameters → channel.inp vs examples/channel fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelOutputParams,
    ChannelParameters,
    ChannelSection,
    ChannelSolver,
    ChannelTProfile,
    ChannelWall,
    MixedDiffParams,
    SurfaceModelParameters,
)

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "channel"

_NO2_MASSFRAC = {"NO2": 0.10, "N2": "*"}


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


def _split_top_level_items(body: str) -> list[str]:
    """Split a tag body into top-level assignments and complete nested tags."""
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
    """Normalize one ``<TAG>...</TAG>`` block with sorted children."""
    block = block.strip()
    open_end = block.find(">")
    close_start = block.rfind("</")
    if open_end < 0 or close_start < 0:
        return _canon_scalars(block)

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
    return _canon_scalars(item)


def _extract_application_blocks(text: str) -> str:
    """Keep SURFACE-MODEL + CHANNEL; drop includes / SPECIES / MECHANISM."""
    cleaned: list[str] = []
    for line in text.splitlines():
        line = _strip_line_comment(line)
        if not line:
            continue
        if line.startswith("{include"):
            continue
        cleaned.append(line)

    text = "\n".join(cleaned)
    # Drop preamble SPECIES / MECHANISM (A-B-generic).
    text = re.sub(
        r"<SPECIES\b[^>]*>.*?</SPECIES>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(
        r"<MECHANISM\b[^>]*>.*?</MECHANISM>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    blocks: list[str] = []
    for pattern in (
        r"<SURFACE-MODEL\b[^>]*>.*?</SURFACE-MODEL>",
        r"<CHANNEL\b[^>]*>.*?</CHANNEL>",
    ):
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            blocks.append(_canonicalize_tag_block(match.group(0)))
    return " ".join(blocks)


def _normalize_channel_inp(text: str) -> str:
    return _extract_application_blocks(text)


def _render(parameters: ChannelParameters) -> str:
    surface_names = set()
    for section in parameters.get("sections", []):
        for wall_key in ("wall", "inwall"):
            wall = section.get(wall_key) or {}
            name = wall.get("mechanism")
            if name is not None:
                surface_names.add(name)

    channel = Channel(
        parameters=parameters,
        surface={name: MagicMock() for name in surface_names},
        species_database=MagicMock(),
        validate_parameters=True,
    )
    name, content = channel._render_application_file()
    assert name == "channel.inp"
    assert content.startswith("{include species.inp}\n")
    return content


def _assert_matches_fixture(parameters: ChannelParameters, fixture: Path) -> None:
    rendered = _normalize_channel_inp(_render(parameters))
    expected = _normalize_channel_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected


def test_A_B_generic_golden() -> None:
    params = ChannelParameters(
        Version="2.0",
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 1.0e-10},
            Fcatgeo=1,
        ),
        basics=ChannelBasics(title="EXAMPLE A-B", ngrid=15, zmax=1, rmax=0.01),
        sections=[
            ChannelSection(
                gaschem=False,
                wall=ChannelWall(surfchem=True),
            )
        ],
        solver=ChannelSolver(hini=1.0e-10, hmax=0.01),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=True,
            file=1,
            monitor=1,
            molefrac=True,
        ),
        inlet=ChannelInlet(T0=300, u0=1, p=1.00e5, molefracs={"A": "*"}),
        tprofile=ChannelTProfile(discrete=[[0.0, 300]]),
    )
    _assert_matches_fixture(params, _EXAMPLES / "A-B-generic" / "channel.inp")


def test_NO_O2_g_golden() -> None:
    params = ChannelParameters(
        Version="2.0",
        basics=ChannelBasics(title="example NO-O2-g", ngrid=15, zmax=1, rmax=0.01),
        sections=[
            ChannelSection(
                gaschem=True,
                wall=ChannelWall(surfchem=False),
            )
        ],
        solver=ChannelSolver(hini=1.0e-10, hmax=0.01),
        output=ChannelOutputParams(
            outg=True,
            outs=False,
            summary=True,
            file=1,
            copy=True,
            monitor=1,
        ),
        inlet=ChannelInlet(T0=300, u0=0.1, p=1.00e5, massfracs=_NO2_MASSFRAC),
        tprofile=ChannelTProfile(discrete=[[0.0, 1123]]),
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-g" / "channel.inp")


def test_NO_O2_sg_golden() -> None:
    params = ChannelParameters(
        Version="2.0",
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 1.0},
            Fcatgeo=20,
            mixed_diff=MixedDiffParams(
                zone={"ngrid": 10, "aspect": 1, "thickness": 1.0e-4},
                porosity=0.5,
                tau=3,
                diameter=4.0e-9,
                solver={"time": 10, "hini": 1.0e-4, "rtol": 1.0e-4, "atol": 1.0e-20},
            ),
            eff_model="NO",
        ),
        basics=ChannelBasics(title="example NO-O2-sg", ngrid=15, zmax=1, rmax=0.01),
        sections=[
            ChannelSection(
                gaschem=True,
                wall=ChannelWall(surfchem=True, mechanism="Pt"),
            )
        ],
        solver=ChannelSolver(hini=1.0e-10, hmax=0.01),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=True,
            file=1,
            copy=True,
            monitor=1,
            molefrac=True,
        ),
        inlet=ChannelInlet(T0=300, u0=0.1, p=1.00e5, massfracs=_NO2_MASSFRAC),
        tprofile=ChannelTProfile(discrete=[[0.0, 1123]]),
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-sg" / "channel.inp")


def test_NO_O2_sg_planar_golden() -> None:
    params = ChannelParameters(
        Version="2.0",
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 1},
            Fcatgeo=20,
        ),
        basics=ChannelBasics(
            title="example NO-O2-sg",
            planar=True,
            ngrid=50,
            zmax="5[cm]",
            rmin="10[mm]",
            rmax="12[mm]",
        ),
        sections=[
            ChannelSection(
                to="2[cm]",
                gaschem=True,
                wall=ChannelWall(surfchem=False),
                inwall=ChannelWall(boundary=True, surfchem=False),
            ),
            ChannelSection(
                to="3[cm]",
                gaschem=True,
                wall=ChannelWall(surfchem=False),
                inwall=ChannelWall(boundary=True, surfchem=True),
            ),
            ChannelSection(
                to="5[cm]",
                gaschem=True,
                wall=ChannelWall(surfchem=False),
                inwall=ChannelWall(boundary=True, surfchem=False),
            ),
        ],
        solver=ChannelSolver(hini=1.0e-10, hmax=0.01),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=True,
            file=1,
            monitor=1,
            molefrac=True,
        ),
        inlet=ChannelInlet(
            T0="300[K]",
            u0="0.1[m/s]",
            p="1[bar]",
            massfracs=_NO2_MASSFRAC,
        ),
        tprofile=ChannelTProfile(discrete=[[0.0, 800]]),
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-sg-planar" / "channel.inp")


def test_NO_O2_2sections_golden() -> None:
    params = ChannelParameters(
        Version="2.0",
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 1.0},
            Fcatgeo=1,
        ),
        basics=ChannelBasics(
            title="EXAMPLE DETCHEM 2 sections",
            ngrid=15,
            zmax=1,
            rmax=0.01,
        ),
        sections=[
            ChannelSection(
                to=0.5,
                gaschem=True,
                wall=ChannelWall(surfchem=True, mechanism="Pt"),
            ),
            ChannelSection(
                to=1,
                gaschem=True,
                wall=ChannelWall(surfchem=True, mechanism="Pt", Fcatgeo=10),
            ),
        ],
        solver=ChannelSolver(hini=1.0e-10, hmax=0.01),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            summary=True,
            file=1,
            copy=True,
            monitor=1,
        ),
        inlet=ChannelInlet(T0=300, u0=0.1, p=1.00e5, massfracs=_NO2_MASSFRAC),
        tprofile=ChannelTProfile(discrete=[[0.0, 750]]),
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-2sections" / "channel.inp")
