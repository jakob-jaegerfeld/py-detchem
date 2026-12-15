"""Smoke tests for BatchOutput .plt resource wiring."""

from __future__ import annotations

from pathlib import Path

from detchem.drivers.Batch import BatchOutput

_REPO_ROOT = Path(__file__).resolve().parents[4]
_PT_FIXTURE = _REPO_ROOT / "examples" / "batch" / "manual_example_pT"
_NOO2_FIXTURE = _REPO_ROOT / "examples" / "batch" / "NO-O2"


def test_batch_output_loads_fixture_mole_plt():
    """Parse a real example ``batch_n_001.plt`` via BatchOutput."""
    assert (_PT_FIXTURE / "batch_n_001.plt").is_file()

    out = BatchOutput(str(_PT_FIXTURE))
    data = out.moles
    assert data.dtype.names is not None
    assert "time" in data.dtype.names
    assert "nC3H6" in data.dtype.names
    assert len(data) > 0
    assert float(data[0]["time"]) == 0.0


def test_batch_output_loads_all_quantity_files_from_pT_fixture():
    """fileNr=1 patterns map to SCHEMA ``batch_{n,c,x,y}_001.plt`` names."""
    out = BatchOutput(str(_PT_FIXTURE))
    assert "time" in out.moles.dtype.names
    assert "cC3H6" in out.concentrations.dtype.names
    assert "xC3H6" in out.mole_fractions.dtype.names
    assert "yC3H6" in out.mass_fractions.dtype.names


def test_batch_output_loads_noo2_fixture_without_mass_fraction_file():
    """NO-O2 writes n/c/x but not y; mole/concentration/mole_fraction still load."""
    out = BatchOutput(str(_NOO2_FIXTURE))
    assert "nNO" in out.moles.dtype.names
    assert len(out.moles) > 0
    assert "xNO2" in out.mole_fractions.dtype.names
