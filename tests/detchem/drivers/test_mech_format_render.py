"""Legacy vs freeform mechanism rendering via DetchemDriver.mech_format."""

from detchem.drivers.Surfprobe import (
    ChemsurfParams,
    Surfprobe,
    SurfprobeParameters,
    SurfaceModelParameters,
)
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism


def _surfprobe(mech: SurfaceMechanism, *, mech_format: str) -> Surfprobe:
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


def test_legacy_mech_format_emits_sidecar_and_file_ref():
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    driver = _surfprobe(mech, mech_format="legacy")
    files = dict(driver.render_input_files())

    sidecar_names = [n for n in files if n.endswith("_mech")]
    assert sidecar_names
    assert "mechanism.inp" in files
    assert "file =" in files["mechanism.inp"]
    assert "<REACTION>" not in files["mechanism.inp"]
    assert "<STICK>" not in files["mechanism.inp"]


def test_freeform_mech_format_inlines_reactions_without_sidecar():
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    driver = _surfprobe(mech, mech_format="freeform")
    files = dict(driver.render_input_files())

    assert not any(n.endswith("_mech") for n in files)
    mech_inp = files["mechanism.inp"]
    assert "file =" not in mech_inp
    assert "<REACTION>" in mech_inp or "<STICK>" in mech_inp
    assert "<COV>" in mech_inp
    assert "epsilon=" in mech_inp
