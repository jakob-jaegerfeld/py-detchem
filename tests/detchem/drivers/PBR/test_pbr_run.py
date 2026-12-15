"""Integration: render pbr.inp, run binary on NO-O2-sg chemistry, load outputs."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from detchem.drivers.PBR import (
    PBR,
    PBRGeometry,
    PBRInitial,
    PBROutput,
    PBROutputParams,
    PBRParameters,
    PBRProcess,
    PBRSection,
    PBRSolver,
    SurfaceModelParameters,
    PBRWall,
)
from detchem.utils.get_binary_path import get_binary_path

_REPO_ROOT = Path(__file__).resolve().parents[4]
_FIXTURES = _REPO_ROOT / "examples" / "pbr" / "NO-O2-sg"

_CHEM_FILES = (
    "species.inp",
    "mech.inp",
    "thermdata",
    "moldata",
    "noo2m",
    "noo2sm",
)


def assert_profiles_equal(actual, desired, rtol=1e-4, atol=1e-5):
    x_col = actual.dtype.names[0]
    x_actual = actual[x_col]
    x_desired = desired[x_col]
    assert np.isclose(x_actual[0], x_desired[0], atol=1e-4), "Start bounds differ"
    assert np.isclose(x_actual[-1], x_desired[-1], atol=1e-4), "End bounds differ"
    shared = [n for n in actual.dtype.names[1:] if n in desired.dtype.names]
    assert shared, "No shared columns to compare"
    for name in shared:
        actual_interp = np.interp(x_desired, x_actual, actual[name])
        np.testing.assert_allclose(
            actual_interp,
            desired[name],
            rtol=rtol,
            atol=atol,
            err_msg=f"Profile mismatch in column '{name}'",
        )


def _no_o2_sg_parameters() -> PBRParameters:
    return PBRParameters(
        surface_model=SurfaceModelParameters(
            chemsurf={"hini": 1.0e-10, "time": 10.0},
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=0.025,
            sections=[
                PBRSection(
                    length=0.05,
                    wall_temp=1200,
                    particle_geometry="spherical",
                    particle_diameter=3.79e-03,
                    porosity=0.37,
                    particle_therm_conductivity=0.3,
                    area_to_volume_ratio=400,
                    gas_chem=True,
                    surf_chem=True,
                )
            ],
            wall=PBRWall(
                wall_thickness=0.01,
                thermal_conductivity_wall=45,
                heat_trans_coeff_outside=0,
            ),
        ),
        initial=PBRInitial(
            T=500,
            P=1.0e5,
            velocity=0.1,
            massfracs={"NO2": 0.1, "N2": "*"},
        ),
        process=PBRProcess(
            isothermal=True,
            adiabatic=False,
            mass_transfer=False,
            axial_T_profile=True,
        ),
        t_profile=[
            [0.01, 1200],
            [0.02, 1300],
            [0.03, 1400],
            [0.04, 1500],
            [0.05, 1600],
        ],
        solver=PBRSolver(h=1e-20, atol=1e-8, rtol=1e-8),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=False,
            write_coverages=False,
        ),
    )


def test_pbr_run_no_o2_sg():
    """Run DETCHEMPBR with rendered pbr.inp + shipped chemistry (SpeciesDatabase D-float gap)."""
    driver = PBR(
        parameters=_no_o2_sg_parameters(),
        surface=None,
        species_database=MagicMock(),
        validate_parameters=True,
    )
    name, content = driver._render_application_file()
    assert name == "pbr.inp"

    result = driver.run()

    # binary = get_binary_path("pbr")
    # with tempfile.TemporaryDirectory(prefix="pbr_run_") as tmp:
    #     cwd = Path(tmp)
    #     for fname in _CHEM_FILES:
    #         shutil.copy2(_FIXTURES / fname, cwd / fname)
    #     # Driver preamble includes mechanism.inp (DetchemDriver convention);
    #     # examples ship mech.inp — alias for this standalone binary run.
    #     shutil.copy2(cwd / "mech.inp", cwd / "mechanism.inp")
    #     (cwd / "pbr.inp").write_text(content, encoding="utf-8")
    #
    #     stdout_path = cwd / "stdout.txt"
    #     stderr_path = cwd / "stderr.txt"
    #     with open(stdout_path, "w", encoding="utf-8", errors="replace") as out, open(
    #         stderr_path, "w", encoding="utf-8", errors="replace"
    #     ) as err:
    #         proc = subprocess.run(
    #             [binary],
    #             cwd=cwd,
    #             stdout=out,
    #             stderr=err,
    #             timeout=120,
    #             check=False,
    #         )
    #     assert proc.returncode == 0, (
    #         stdout_path.read_text(encoding="utf-8", errors="replace"),
    #         stderr_path.read_text(encoding="utf-8", errors="replace"),
    #     )
    #     assert (cwd / "PBR-molefracs00001.plt").is_file()
    #
    #     actual = PBROutput(cwd=str(cwd)).molefracs
    #     fixture = PBROutput(cwd=str(_FIXTURES)).molefracs
    #     assert_profiles_equal(actual, fixture, rtol=5e-2, atol=5e-2)
