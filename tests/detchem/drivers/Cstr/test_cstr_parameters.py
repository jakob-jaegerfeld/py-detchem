"""Validation tests for CstrParameters."""

from unittest.mock import MagicMock

import pytest

from detchem.drivers.Cstr import (
    Cstr,
    CstrInitial,
    CstrInlet,
    CstrParameters,
)


def _valid_parameters() -> CstrParameters:
    return CstrParameters(
        INITIAL=CstrInitial(T=1200.0, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        INLET=CstrInlet(T=1200.0, Vflux=0.01, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        time=100.0,
        **{"p/Pa": 100000.0},
        volume=1.0,
        surface=1.0,
        isothermal=False,
    )


def test_cstr_validates_parameters_by_default() -> None:
    with pytest.raises(ValueError, match=r"Missing parameter: '(INITIAL|INLET|time)'"):
        Cstr(parameters={}, species_database=MagicMock())  # type: ignore[arg-type]


def test_cstr_accepts_valid_parameters() -> None:
    cstr = Cstr(
        parameters=_valid_parameters(),
        species_database=MagicMock(),
        validate_parameters=True,
    )
    assert cstr.parameters["time"] == 100.0
    assert cstr.parameters["INITIAL"]["T"] == 1200.0
    assert cstr.validate_parameters is True


def test_cstr_skips_validation_when_disabled() -> None:
    custom = {
        "INITIAL": {"T": 1000.0},
        "INLET": {"T": 1000.0, "Vflux": 0.1},
        "time": 1.0,
        "my_experimental_block": {"foo": 1},
    }
    cstr = Cstr(
        parameters=custom,
        species_database=MagicMock(),
        validate_parameters=False,
    )
    assert cstr.parameters["my_experimental_block"]["foo"] == 1


def test_cstr_rejects_wrong_types_when_validating() -> None:
    params = _valid_parameters()
    bad = dict(params)
    bad["isothermal"] = "maybe"
    with pytest.raises(TypeError, match="isothermal"):
        Cstr(
            parameters=bad,  # type: ignore[arg-type]
            species_database=MagicMock(),
            validate_parameters=True,
        )
