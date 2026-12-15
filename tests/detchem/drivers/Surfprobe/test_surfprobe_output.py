"""Unit tests for SurfprobeOutput.coverages from stdout.log."""

from __future__ import annotations

import shutil
from pathlib import Path

from detchem.DETCHEM_GLOBALS import STDOUT_FILE_NAME
from detchem.drivers.Surfprobe import SurfprobeOutput

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLE_OUTPUT = _REPO_ROOT / "examples" / "surfprobe" / "NO-O2-sg" / "output.txt"

EXPECTED_COVERAGES = {
    "PT(s)": 0.44510821735842770,
    "O(s)": 0.55478603279999639,
    "NO2(s)": 1.0550724460620868e-004,
    "NO(s)": 1.3443609410418216e-007,
}


def test_coverages_from_example_output(tmp_path: Path) -> None:
    shutil.copyfile(_EXAMPLE_OUTPUT, tmp_path / STDOUT_FILE_NAME)
    output = SurfprobeOutput(str(tmp_path))
    coverages = output.coverages

    assert set(EXPECTED_COVERAGES) <= set(coverages)
    for name, expected in EXPECTED_COVERAGES.items():
        assert coverages[name] == expected, f"coverage mismatch for {name}"
