"""Unit tests for PBR.equil() parameter forwarding from molefracs."""

from unittest.mock import MagicMock, patch

import numpy as np

from detchem.drivers.PBR import (
    PBR,
    PBRGeometry,
    PBRInitial,
    PBRParameters,
    PBRSection,
)


def _pbr_params() -> PBRParameters:
    return PBRParameters(
        geometry=PBRGeometry(
            sections=[PBRSection(length=0.1, wall_temp=500, surf_chem=True)],
        ),
        initial=PBRInitial(
            T=500.0,
            velocity=0.1,
            P=1e5,
            molefracs={"NO": 0.1, "N2": "*"},
        ),
    )


def _fake_molefracs() -> np.ndarray:
    return np.array(
        [
            (0.0, 400.0, 410.0, 1.0e5, 0.1, 0.9),
            (0.05, 500.0, 510.0, 9.5e4, 0.2, 0.8),
        ],
        dtype=[
            ("z", float),
            ("T_gas", float),
            ("T_surface", float),
            ("P", float),
            ("XNO", float),
            ("XN2", float),
        ],
    )


def _fake_equil_row() -> np.ndarray:
    return np.array(
        [(500.0, 1e5, 0.15, 0.85)],
        dtype=[("T", float), ("p", float), ("XNO", float), ("XN2", float)],
    )


def _run_equil_capturing_instances(pbr: PBR) -> list:
    molefracs = _fake_molefracs()
    pbr_output = MagicMock()
    pbr_output.molefracs = molefracs
    pbr_result = MagicMock()
    pbr_result.success = True
    pbr_result.output = pbr_output

    captured: list = []

    def fake_run_multiple(instances, run_driver_args=None):
        captured.extend(instances)
        results = []
        for _ in instances:
            r = MagicMock()
            r.success = True
            r.output.equil = _fake_equil_row()
            r.error_message = None
            results.append(r)
        return results

    with (
        patch.object(pbr, "run", return_value=pbr_result),
        patch(
            "detchem.drivers.PBR.PBRDriver.run_multiple",
            side_effect=fake_run_multiple,
        ),
    ):
        pbr.equil(number_of_axial_positions=2, cleanup=False)

    return captured


def test_equil_forwards_t_gas_and_local_p_from_molefracs() -> None:
    pbr = PBR(
        parameters=_pbr_params(),
        species_database=MagicMock(),
    )
    captured = _run_equil_capturing_instances(pbr)

    assert len(captured) == 2
    expected = [
        {"T": 400.0, "p": 1.0e5, "NO": 0.1, "N2": 0.9},
        {"T": 500.0, "p": 9.5e4, "NO": 0.2, "N2": 0.8},
    ]
    for equil, exp in zip(captured, expected):
        assert equil.parameters["const"] == ["T", "p"]
        assert equil.parameters["T"] == exp["T"]
        assert equil.parameters["p"] == exp["p"]
        assert equil.parameters["molefracs"]["NO"] == exp["NO"]
        assert equil.parameters["molefracs"]["N2"] == exp["N2"]
        assert equil.parameters["species"] == ["NO", "N2"]
