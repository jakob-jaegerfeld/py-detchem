"""Unit tests for BatchOutput.conversion from mole amounts (gas phase only)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from detchem.drivers.Batch import BatchOutput

_REPO_ROOT = Path(__file__).resolve().parents[4]
_FIXTURE = _REPO_ROOT / "examples" / "batch" / "NO-O2"


def test_conversion_zero_at_t0_and_matches_mole_ratio() -> None:
    output = BatchOutput(cwd=str(_FIXTURE))
    mole = output.moles
    mole_fraction = output.mole_fractions
    conversion = output.conversions

    out_names = [c[1:] for c in mole_fraction.dtype.names if c.startswith("x")]
    assert out_names
    assert "time" in conversion.dtype.names
    for name in out_names:
        assert name in conversion.dtype.names

    # Gas-only: no surface cov* names and no extra non-gas mole columns
    conv_species = [c for c in conversion.dtype.names if c != "time"]
    assert conv_species == out_names
    assert not any(c.startswith("cov") for c in conv_species)

    np.testing.assert_allclose(conversion["time"], mole["time"])

    for name in out_names:
        n = np.asarray(mole[f"n{name}"], dtype=float)
        n_0 = float(n[0])
        if n_0 != 0.0:
            assert conversion[name][0] == 0.0
            expected = 1.0 - n / n_0
            np.testing.assert_allclose(conversion[name], expected, rtol=1e-12, atol=1e-15)
        else:
            np.testing.assert_array_equal(conversion[name], 0.0)
