"""Unit tests for Batch.equil() mode-dependent Equil constraints."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from detchem.drivers.Batch import Batch, BatchParameters


def _fake_mole_fractions() -> np.ndarray:
    return np.array(
        [
            (0.0, 1.0e5, 1.0, 400.0, 0.1, 0.9),
            (5.0, 9.5e4, 1.2, 500.0, 0.2, 0.8),
        ],
        dtype=[
            ("time", float),
            ("p", float),
            ("V", float),
            ("T", float),
            ("xNO", float),
            ("xN2", float),
        ],
    )


def _fake_equil_row() -> np.ndarray:
    return np.array(
        [(500.0, 1e5, 0.15, 0.85)],
        dtype=[("T", float), ("p", float), ("XNO", float), ("XN2", float)],
    )


def _run_equil_capturing_instances(batch: Batch) -> list:
    mole_fractions = _fake_mole_fractions()
    batch_output = MagicMock()
    batch_output.mole_fractions = mole_fractions
    batch_result = MagicMock()
    batch_result.success = True
    batch_result.output = batch_output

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
        patch.object(batch, "run", return_value=batch_result),
        patch(
            "detchem.drivers.Batch.BatchDriver.run_multiple",
            side_effect=fake_run_multiple,
        ),
    ):
        batch.equil(number_of_time_points=2, cleanup=False)

    return captured


def _batch(parameters: BatchParameters) -> Batch:
    return Batch(parameters=parameters, species_database=MagicMock())


def test_equil_mode_v_and_t_profiles() -> None:
    """Mode 1: V_PROFILE + T_PROFILE → const V T."""
    batch = _batch(
        BatchParameters(
            **{
                "time": 10.0,
                "p/Pa": 1e5,
                "MOLEFRAC": {"NO": 0.1, "N2": "*"},
                "V_PROFILE": [[0.0, 1.0], [10.0, 1.2]],
                "T_PROFILE": [[0.0, 400.0], [10.0, 500.0]],
            }
        )
    )
    captured = _run_equil_capturing_instances(batch)

    assert len(captured) == 2
    expected = [
        {"T": 400.0, "V": 1.0, "NO": 0.1, "N2": 0.9},
        {"T": 500.0, "V": 1.2, "NO": 0.2, "N2": 0.8},
    ]
    for equil, exp in zip(captured, expected):
        assert equil.parameters["const"] == ["V", "T"]
        assert equil.parameters["T"] == exp["T"]
        assert equil.parameters["V"] == exp["V"]
        assert "p" not in equil.parameters
        assert equil.parameters["molefracs"]["NO"] == exp["NO"]
        assert equil.parameters["molefracs"]["N2"] == exp["N2"]
        assert equil.parameters["species"] == ["NO", "N2"]


def test_equil_mode_p_and_t_profiles() -> None:
    """Mode 2: P_PROFILE + T_PROFILE → const p T."""
    batch = _batch(
        BatchParameters(
            **{
                "time": 10.0,
                "V/m3": 1.0,
                "MOLEFRAC": {"NO": 0.1, "N2": "*"},
                "P_PROFILE": [[0.0, 1.0e5], [10.0, 9.5e4]],
                "T_PROFILE": [[0.0, 400.0], [10.0, 500.0]],
            }
        )
    )
    captured = _run_equil_capturing_instances(batch)

    assert len(captured) == 2
    expected = [
        {"T": 400.0, "p": 1.0e5, "NO": 0.1, "N2": 0.9},
        {"T": 500.0, "p": 9.5e4, "NO": 0.2, "N2": 0.8},
    ]
    for equil, exp in zip(captured, expected):
        assert equil.parameters["const"] == ["p", "T"]
        assert equil.parameters["T"] == exp["T"]
        assert equil.parameters["p"] == exp["p"]
        assert "V" not in equil.parameters
        assert equil.parameters["molefracs"]["NO"] == exp["NO"]
        assert equil.parameters["molefracs"]["N2"] == exp["N2"]


def test_equil_mode_v_profile_const_quantity() -> None:
    """Mode 3: V_PROFILE + CONST_QUANTITY → const H V (Batch H or Q)."""
    batch = _batch(
        BatchParameters(
            **{
                "time": 10.0,
                "p/Pa": 1e5,
                "MOLEFRAC": {"NO": 0.1, "N2": "*"},
                "V_PROFILE": [[0.0, 1.0], [10.0, 1.2]],
                "CONST_QUANTITY": {"T/K": 400.0, "const_quantity": "Q"},
            }
        )
    )
    captured = _run_equil_capturing_instances(batch)

    assert len(captured) == 2
    for equil, exp_v, exp_t in zip(captured, [1.0, 1.2], [400.0, 500.0]):
        assert equil.parameters["const"] == ["H", "V"]
        assert equil.parameters["T"] == exp_t
        assert equil.parameters["V"] == exp_v
        assert "p" not in equil.parameters


def test_equil_mode_p_profile_const_quantity() -> None:
    """Mode 4: P_PROFILE + CONST_QUANTITY → const H p (Batch H or Q)."""
    batch = _batch(
        BatchParameters(
            **{
                "time": 10.0,
                "V/m3": 1.0,
                "MOLEFRAC": {"NO": 0.1, "N2": "*"},
                "P_PROFILE": [[0.0, 1.0e5], [10.0, 9.5e4]],
                "CONST_QUANTITY": {"T/K": 400.0, "const_quantity": "H"},
            }
        )
    )
    captured = _run_equil_capturing_instances(batch)

    assert len(captured) == 2
    for equil, exp_p, exp_t in zip(captured, [1.0e5, 9.5e4], [400.0, 500.0]):
        assert equil.parameters["const"] == ["H", "p"]
        assert equil.parameters["T"] == exp_t
        assert equil.parameters["p"] == exp_p
        assert "V" not in equil.parameters


def test_equil_rejects_missing_reactor_mode() -> None:
    batch = _batch(
        BatchParameters(
            **{
                "time": 10.0,
                "p/Pa": 1e5,
                "V/m3": 1.0,
                "MOLEFRAC": {"NO": 0.1, "N2": "*"},
                "T_PROFILE": [[0.0, 400.0]],
            }
        )
    )
    with pytest.raises(ValueError, match="V_PROFILE or P_PROFILE"):
        _run_equil_capturing_instances(batch)
