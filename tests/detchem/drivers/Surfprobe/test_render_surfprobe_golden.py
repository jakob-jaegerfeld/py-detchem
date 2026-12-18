"""Golden tests: SurfprobeParameters → surfprobe.inp vs examples/surfprobe fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.Surfprobe import (
    ChemsurfParams,
    Surfprobe,
    SurfprobeParameters,
    SurfprobeSurface,
    SurfaceModelParameters,
)

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "surfprobe"


def _normalize_surfprobe_inp(text: str) -> str:
    """Collapse comments / includes / whitespace / = spacing / Fortran exponents."""
    cleaned: list[str] = []
    for line in text.splitlines():
        for sep in ("#", "!"):
            if sep in line:
                line = line[: line.index(sep)]
        line = line.strip()
        if not line or line.startswith("{include"):
            continue
        cleaned.append(line)

    text = " ".join(cleaned)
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


def _render(parameters: SurfprobeParameters) -> str:
    driver = Surfprobe(
        parameters=parameters,
        surface=None,
        species_database=MagicMock(),
        validate_parameters=True,
    )
    name, content = driver._render_application_file()
    assert name == "surfprobe.inp"
    assert content.startswith("{include species.inp}\n")
    assert "{include mechanism.inp}" in content
    return content


def _assert_matches_fixture(parameters: SurfprobeParameters, fixture: Path) -> None:
    rendered = _normalize_surfprobe_inp(_render(parameters))
    expected = _normalize_surfprobe_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected, (
        f"Mismatch for {fixture}\n--- rendered ---\n{rendered}\n"
        f"--- expected ---\n{expected}"
    )


def test_NO_O2_sg_golden() -> None:
    params = SurfprobeParameters(
        surface_model=SurfaceModelParameters(
            chemsurf=ChemsurfParams(
                time=100,
                analytical=False,
                write_file=True,
            ),
            Fcatgeo=1,
        ),
        T=1200,
        p="1.0d05",
        molefracs={"NO2": 0.1, "N2": 0.9},
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2-sg" / "surfprobe.inp")


def test_surface_initial_nested_render() -> None:
    params = SurfprobeParameters(
        T=1200,
        p=1.0e5,
        molefracs={"NO2": 0.1, "N2": "*"},
        surface=SurfprobeSurface(
            initial={"PT(s)": "*", "O(s)": 0.1},
        ),
    )
    rendered = _render(params)
    assert "<SURFACE>" in rendered
    assert "<INITIAL>" in rendered
    assert "PT(s) *" in rendered
    assert "O(s) 0.1" in rendered
    assert "</INITIAL>" in rendered
    assert "</SURFACE>" in rendered
    # Coverages must nest under INITIAL, not sit as bare SURFACE children.
    surface_block = rendered[rendered.index("<SURFACE>") : rendered.index("</SURFACE>")]
    assert surface_block.index("<INITIAL>") < surface_block.index("PT(s) *")
    assert surface_block.index("O(s) 0.1") < surface_block.index("</INITIAL>")


def test_surface_without_initial_omitted() -> None:
    params = SurfprobeParameters(
        T=1200,
        p=1.0e5,
        molefracs={"NO2": 0.1, "N2": "*"},
        surface=SurfprobeSurface(),
    )
    rendered = _render(params)
    assert "<SURFACE>" not in rendered
    assert "<INITIAL>" not in rendered
