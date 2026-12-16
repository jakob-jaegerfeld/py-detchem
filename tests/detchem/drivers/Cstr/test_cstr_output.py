"""CstrOutput loaders for primary PLT, cascade sections, and cascade.txt."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from detchem.drivers.Cstr import CstrOutput

# Layout matches DETCHEM Tecplot + BatchOutput skiprows=[0, 1]:
# line 0 title, line 1 "VARIABLES =", line 2 column names, then data.
_PLT_HEADER = """\
TITLE = "DETCHEM CSTR"
VARIABLES =
             time	      temperature	            XNO2	             XN2	            YNO2	             YN2
  0.00000000E+000	  1.20000000E+003	  1.00000000E-001	  9.00000000E-001	  1.50000000E-001	  8.50000000E-001
  5.00000000E-002	  1.10000000E+003	  8.00000000E-002	  9.20000000E-001	  1.20000000E-001	  8.80000000E-001
"""


@pytest.fixture()
def cstr_run_dir(tmp_path: Path) -> Path:
    (tmp_path / "cstr001.plt").write_text(_PLT_HEADER, encoding="utf-8")
    (tmp_path / "cstr002.plt").write_text(
        _PLT_HEADER.replace("1.20000000E+003", "1.15000000E+003"),
        encoding="utf-8",
    )
    (tmp_path / "cascade.txt").write_text(
        " num\trelative position\n"
        "           1 \t  0.10000000000000001     \n"
        "           2 \t  0.20000000000000001     \n"
        "          10 \t   1.0000000000000000     \n",
        encoding="utf-8",
    )
    return tmp_path


def test_cstr_primary_plt(cstr_run_dir: Path) -> None:
    out = CstrOutput(str(cstr_run_dir))
    data = out.cstr
    assert "time" in data.dtype.names
    assert len(data) == 2
    assert data["time"][0] == pytest.approx(0.0)
    assert data["temperature"][0] == pytest.approx(1200.0)


def test_cstr_section_and_sections(cstr_run_dir: Path) -> None:
    out = CstrOutput(str(cstr_run_dir))
    s1 = out.section(1)
    s2 = out.section(2)
    assert s1["temperature"][0] == pytest.approx(1200.0)
    assert s2["temperature"][0] == pytest.approx(1150.0)

    sections = out.sections
    assert set(sections.keys()) == {1, 2}
    assert sections[1]["temperature"][0] == pytest.approx(1200.0)

    with pytest.raises(ValueError, match=">= 1"):
        out.section(0)


def test_cstr_cascade_txt(cstr_run_dir: Path) -> None:
    out = CstrOutput(str(cstr_run_dir))
    cascade = out.cascade
    assert cascade.dtype.names == ("num", "relative position")
    assert len(cascade) == 3
    assert cascade["num"][-1] == pytest.approx(10.0)
    assert cascade["relative position"][-1] == pytest.approx(1.0)
    assert isinstance(cascade, np.ndarray)


def test_cstr_cascade_missing_file(tmp_path: Path) -> None:
    out = CstrOutput(str(tmp_path))
    with pytest.raises(FileNotFoundError):
        _ = out.cascade
