"""Tests for Surfprobe stdout Fluxes / Coverage parsing."""

from pathlib import Path

from detchem.drivers.Surfprobe.surfprobe_stdout import parse_surfprobe_stdout

FIXTURE_DIR = Path(__file__).resolve().parent / "surfprobe_2"
STDOUT_PATH = FIXTURE_DIR / "stdout_no_washcoat.log"

EXPECTED_COVERAGES = {
    "Pd(s)": 5.4175980353370792e-005,
    "O(s)": 0.99994543625394994,
    "H(s)": 0.0,
    "H2O(s)": 0.0,
    "CO(s)": 0.0,
    "CO2(s)": 0.0,
    "OH(s)": 0.0,
    "C(s)": 0.0,
    "CH4(s)": 0.0,
    "CH(s)": 0.0,
    "CH2(s)": 0.0,
    "CH3(s)": 0.0,
    "H3CO(s)": 0.0,
    "H2(s)": 0.0,
    "O2(s)": 0.0,
    "COOH(s)": 0.0,
    "N(s)": 2.5068138561937291e-013,
    "NO(s)": 1.1613116826815575e-008,
    "NO2(s)": 3.7614885408898061e-007,
    "N2O(s)": 9.1432202563910720e-015,
    "NH3(s)": 0.0,
    "NH(s)": 0.0,
    "NH2(s)": 0.0,
    "N2(s)": 2.2058930626032350e-012,
}

EXPECTED_FLUXES = {
    "rate_O2": 0.16607974e-05,
    "rate_CO": 0.0,
    "rate_CO2": 0.0,
    "rate_H2": 0.0,
    "rate_H2O": 0.0,
    "rate_NO": 0.33215944e-05,
    "rate_CH4": 0.0,
    "rate_NO2": -0.33215944e-05,
    "rate_N2O": -0.30078829e-12,
    "rate_NH3": 0.0,
    "rate_N2": 0.30077996e-12,
}


def test_parse_surfprobe_stdout_no_washcoat():
    stdout_string = STDOUT_PATH.read_text(encoding="latin-1")
    rates, coverages = parse_surfprobe_stdout(stdout_string)

    assert set(EXPECTED_COVERAGES) <= set(coverages)
    for name, expected in EXPECTED_COVERAGES.items():
        assert coverages[name] == expected, f"coverage mismatch for {name}"

    assert set(EXPECTED_FLUXES) <= set(rates)
    for key, expected in EXPECTED_FLUXES.items():
        assert rates[key] == expected, f"flux mismatch for {key}"
