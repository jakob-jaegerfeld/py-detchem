"""Tests for default Batch OUTPUT injection and fixed fileNr."""

from __future__ import annotations

from unittest.mock import MagicMock

from detchem.drivers.Batch import Batch, BatchOutputParams, BatchParameters
from detchem.drivers.Batch.render_batch import (
    DEFAULT_BATCH_OUTPUT,
    ensure_default_batch_output,
)


def test_ensure_default_batch_output_injects_all_quantity_files():
    params = ensure_default_batch_output({"time": 1.0})
    assert params["OUTPUT"] == DEFAULT_BATCH_OUTPUT
    assert "dt_out" not in params["OUTPUT"]
    assert params["OUTPUT"]["fileNr"] == 1


def test_ensure_default_batch_output_forces_fileNr_on_user_output():
    params = ensure_default_batch_output(
        {
            "time": 1.0,
            "OUTPUT": BatchOutputParams(
                mole=True,
                mass_fraction=False,
                dt_out=0.1,
            ),
        }
    )
    assert params["OUTPUT"]["fileNr"] == 1
    assert params["OUTPUT"]["dt_out"] == 0.1
    assert params["OUTPUT"]["mass_fraction"] is False


def test_render_rejects_user_fileNr_via_validation():
    try:
        Batch(
            parameters=BatchParameters(
                **{
                    "time": 1.0,
                    "p/Pa": 1e5,
                    "V_PROFILE": [[0.0, 0.001]],
                    "T_PROFILE": [[0.0, 300.0]],
                    "MOLEFRAC": {"AR": "*"},
                    "OUTPUT": {"mole": True, "fileNr": 2},
                }
            ),
            species_database=MagicMock(),
        )
    except ValueError as exc:
        assert "fileNr" in str(exc)
    else:
        raise AssertionError("Expected ValueError for OUTPUT.fileNr")


def test_render_application_file_includes_default_output():
    batch = Batch(
        parameters=BatchParameters(
            **{
                "time": 1.0,
                "p/Pa": 1e5,
                "V_PROFILE": [[0.0, 0.001]],
                "T_PROFILE": [[0.0, 300.0]],
                "MOLEFRAC": {"AR": "*"},
            }
        ),
        species_database=MagicMock(),
    )
    _, content = batch._render_application_file()
    assert "<OUTPUT>" in content
    assert "mole = y" in content or "mole=y" in content.replace(" ", "")
    assert "concentration" in content
    assert "mole_fraction" in content
    assert "mass_fraction" in content
    assert "fileNr" in content
    assert "dt_out" not in content
