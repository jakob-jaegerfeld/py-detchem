from unittest.mock import MagicMock

import pytest

from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
)


def _valid_parameters() -> ChannelParameters:
    return ChannelParameters(
        basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
        inlet=ChannelInlet(T0=300.0, u0=0.1, p=1e5, molefracs={"NO2": 0.1, "N2": "*"}),
        sections=[
            ChannelSection(
                gaschem=False,
                wall=ChannelWall(surfchem=True, mechanism="Pt"),
            )
        ],
    )


def test_channel_validates_parameters_by_default() -> None:
    with pytest.raises(ValueError, match=r"Missing parameter: '(basics|inlet|sections)'"):
        Channel(parameters={}, species_database=MagicMock())  # type: ignore[arg-type]


def test_channel_accepts_valid_parameters() -> None:
    channel = Channel(
        parameters=_valid_parameters(),
        species_database=MagicMock(),
        validate_parameters=True,
    )
    assert channel.parameters["basics"]["ngrid"] == 15
    assert channel.validate_parameters is True
    assert channel.surface == {}


def test_channel_skips_validation_when_disabled() -> None:
    custom = {
        "basics": {"zmax": 0.1, "rmax": 1e-3, "ngrid": 15, "planar": True},
        "inlet": {"T0": 300.0, "u0": 0.1},
        "my_experimental_block": {"foo": 1},
    }
    channel = Channel(
        parameters=custom,
        species_database=MagicMock(),
        validate_parameters=False,
    )
    assert channel.parameters["my_experimental_block"]["foo"] == 1
    assert channel.validate_parameters is False


def test_channel_rejects_wrong_types_when_validating() -> None:
    params = _valid_parameters()
    params["basics"]["ngrid"] = "15"  # type: ignore[typeddict-item]
    with pytest.raises(TypeError, match=r"basics\.ngrid"):
        Channel(parameters=params, species_database=MagicMock(), validate_parameters=True)
