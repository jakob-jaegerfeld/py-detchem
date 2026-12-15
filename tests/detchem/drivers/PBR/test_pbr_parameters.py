"""TypedDict validation for PBR parameters."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from detchem.drivers.PBR import (
    PBR,
    PBRGeometry,
    PBRInitial,
    PBRParameters,
    PBRSection,
)


def test_validate_parameters_accepts_valid() -> None:
    params = PBRParameters(
        geometry=PBRGeometry(
            sections=[PBRSection(length=0.1)],
        ),
        initial=PBRInitial(T=300, velocity=1.0, molefracs={"N2": "*"}),
    )
    driver = PBR(
        parameters=params,
        species_database=MagicMock(),
        validate_parameters=True,
    )
    assert driver.parameters["geometry"]["sections"][0]["length"] == 0.1


def test_validate_parameters_rejects_wrong_type() -> None:
    with pytest.raises(Exception):
        PBR(
            parameters={
                "geometry": {"sections": "not-a-list"},
                "initial": {"T": 300, "velocity": 1.0},
            },
            species_database=MagicMock(),
            validate_parameters=True,
        )
