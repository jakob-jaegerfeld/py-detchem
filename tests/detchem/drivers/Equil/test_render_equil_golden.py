"""Golden tests: EquilParameters → equil.inp vs examples/equil fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.Equil import Equil, EquilCondensed, EquilParameters, EquilTRange

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "equil"

_GAS_SPECIES = ["H2", "O2", "OH", "H2O", "H", "O", "H2O2", "CH4", "CO2", "CO", "N2"]


def _normalize_equil_inp(text: str) -> str:
    """Collapse comments / whitespace / = spacing / Fortran exponents for compare."""
    cleaned: list[str] = []
    for line in text.splitlines():
        for sep in ("#", "!"):
            if sep in line:
                line = line[: line.index(sep)]
        line = line.strip()
        if line:
            cleaned.append(line)

    text = " ".join(cleaned)
    text = re.sub(r"\s*=\s*", "=", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(\d+\.?\d*)[dD]([+-]?\d+)", r"\1e\2", text)
    text = re.sub(r"(?<![\d.])\.(\d+)", r"0.\1", text)

    def _canon_float_token(match: re.Match[str]) -> str:
        return format(float(match.group(0)), ".15g")

    text = re.sub(r"(?<![\w./\[])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?(?![\w./\]])", _canon_float_token, text)
    return text.strip()


def _render(parameters: EquilParameters) -> str:
    equil = Equil(parameters=parameters, species_database=MagicMock())
    name, content = equil._render_application_file()
    assert name == "equil.inp"
    return content


def _assert_matches_fixture(parameters: EquilParameters, fixture: Path) -> None:
    rendered = _normalize_equil_inp(_render(parameters))
    expected = _normalize_equil_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected


def test_manual_example_golden() -> None:
    params = EquilParameters(
        species=_GAS_SPECIES,
        const=["p", "T"],
        T=1000.0,
        condensed=[EquilCondensed(species="C", density=2260.0)],
        molefracs={"CH4": 0.15, "O2": 0.15, "N2": "*"},
        atol="1.d-20",
        rtol="1.d-6",
        Ttol=0.1,
    )
    _assert_matches_fixture(params, _EXAMPLES / "manual_example" / "equil.inp")


def test_manual_example_t_range_golden() -> None:
    params = EquilParameters(
        species=_GAS_SPECIES,
        const=["p", "T"],
        T=EquilTRange(**{"from": 500.0, "to": 1200.0, "step": 50.0}),
        condensed=[EquilCondensed(species="C", density=2260.0)],
        molefracs={"CH4": 0.15, "O2": 0.15, "N2": "*"},
        atol="1.d-20",
        rtol="1.d-6",
        Ttol=0.1,
    )
    _assert_matches_fixture(
        params, _EXAMPLES / "manual_example" / "T_range_generated" / "equil.inp"
    )


def test_methane_golden() -> None:
    params = EquilParameters(
        species=_GAS_SPECIES,
        const=["p", "T"],
        p="1013.25[hPa]",
        T=EquilTRange(
            **{"from": "100[degC]", "to": "1000[degC]", "step": "10[K]"}
        ),
        condensed=[EquilCondensed(species="C", density="2.26 [g/cm3]")],
        molefracs={"CH4": 0.15, "O2": 0.15, "N2": "*"},
        atol="1.d-20",
        rtol="1.d-6",
        Ttol=0.1,
    )
    _assert_matches_fixture(params, _EXAMPLES / "methane" / "equil.inp")


def test_water_golden() -> None:
    params = EquilParameters(
        species=["H2O", "N2"],
        const=["V", "T"],
        p="0.1 [bar]",
        V="1 [L]",
        T=EquilTRange(
            **{"from": "10[degC]", "to": "200[degC]", "step": "10[K]"}
        ),
        condensed=[EquilCondensed(species="H2O(L)", density="1000 [kg/m3]")],
        molefracs={"H2O(L)": 0.999, "N2": "*"},
        atol="1.d-20",
        rtol="1.d-6",
        Ttol=0.1,
    )
    _assert_matches_fixture(params, _EXAMPLES / "water" / "equil.inp")
