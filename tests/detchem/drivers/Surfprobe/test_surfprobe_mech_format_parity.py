"""Legacy vs freeform mechanism format: Surfprobe results should roughly match."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from detchem.drivers.Surfprobe import (
    ChemsurfParams,
    Surfprobe,
    SurfprobeParameters,
    SurfaceModelParameters,
)
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.utils.get_binary_path import get_binary_path


def _surfprobe_binary_available() -> bool:
    try:
        return Path(get_binary_path("surfprobe")).is_file()
    except FileNotFoundError:
        return False


pytestmark = pytest.mark.skipif(
    not _surfprobe_binary_available(),
    reason="surfprobe binary not found (set DETCHEM_BINARY_DIR or py-detchem init)",
)


def _make_driver(*, mech_format: str) -> Surfprobe:
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    return Surfprobe(
        parameters=SurfprobeParameters(
            surface_model=SurfaceModelParameters(
                chemsurf=ChemsurfParams(time=10),
                Fcatgeo=1,
            ),
            p="1.0d05",
            molefracs={"CO": 0.5, "H2": 0.5},
            T=673.15,
        ),
        surface=mech,
        species_database=mech.species_database,
        mech_format=mech_format,  # type: ignore[arg-type]
    )


def test_legacy_and_freeform_surfprobe_results_match():
    legacy = _make_driver(mech_format="legacy")
    freeform = _make_driver(mech_format="freeform")

    legacy_result = legacy.run(ignore_cache=True, hide_logs=True)
    freeform_result = freeform.run(ignore_cache=True, hide_logs=True)

    assert legacy_result.success, (
        f"legacy run failed: status={legacy_result.status} "
        f"dir={legacy_result.directory} msg={legacy_result.error_message}"
    )
    assert freeform_result.success, (
        f"freeform run failed: status={freeform_result.status} "
        f"dir={freeform_result.directory} msg={freeform_result.error_message}"
    )

    legacy_fluxes = legacy_result.output.surface_fluxes
    freeform_fluxes = freeform_result.output.surface_fluxes
    assert set(legacy_fluxes) == set(freeform_fluxes)
    for name in legacy_fluxes:
        np.testing.assert_allclose(
            freeform_fluxes[name],
            legacy_fluxes[name],
            rtol=1e-4,
            atol=1e-12,
            err_msg=f"surface flux mismatch for {name}",
        )

    legacy_cov = legacy_result.output.coverages
    freeform_cov = freeform_result.output.coverages
    assert set(legacy_cov) == set(freeform_cov)
    for name in legacy_cov:
        np.testing.assert_allclose(
            freeform_cov[name],
            legacy_cov[name],
            rtol=1e-4,
            atol=1e-12,
            err_msg=f"coverage mismatch for {name}",
        )
