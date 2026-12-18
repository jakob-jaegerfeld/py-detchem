"""Unit tests for PBROutput.conversion from molefracs (fdot * X)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from detchem.drivers.PBR import PBROutput

_REPO_ROOT = Path(__file__).resolve().parents[4]
_FIXTURE = _REPO_ROOT / "examples" / "pbr" / "CPOX"


def test_conversion_zero_at_inlet_and_matches_fdot_times_x() -> None:
    output = PBROutput(cwd=str(_FIXTURE))
    molefracs = output.molefracs
    conversion = output.conversions

    species = [c for c in molefracs.dtype.names if c.startswith("X")]
    assert "z" in conversion.dtype.names
    for col in species:
        assert col in conversion.dtype.names

    np.testing.assert_allclose(conversion["z"], molefracs["z"])

    fdot = np.asarray(molefracs["fdot"], dtype=float)
    fdot_in = float(fdot[0])

    for col in species:
        x = np.asarray(molefracs[col], dtype=float)
        n_dot_in = fdot_in * float(x[0])
        # Inlet conversion is zero for species present at inlet
        if n_dot_in != 0.0:
            assert conversion[col][0] == 0.0
            expected = 1.0 - (fdot * x) / n_dot_in
            np.testing.assert_allclose(conversion[col], expected, rtol=1e-12, atol=1e-15)
            # Uses molar flow, not mole-fraction ratio alone
            x_only = 1.0 - x / float(x[0])
            if not np.allclose(fdot, fdot_in):
                assert not np.allclose(conversion[col], x_only)
        else:
            np.testing.assert_array_equal(conversion[col], 0.0)
