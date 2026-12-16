"""Smoke tests for Channel axial kinetic and thermodynamic DRC."""

from pathlib import Path

import numpy as np

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelOutputParams,
    ChannelParameters,
    ChannelSection,
    ChannelSolver,
    ChannelTProfile,
    ChannelWall,
    SurfaceModelParameters,
)
from detchem.drivers.Channel.ChannelDriver import ChemsurfParams, EffModelParams, RandomPoreParams

FIXTURES_DIR = Path(__file__).resolve().parents[4] / "examples" / "channel" / "NO-CO"


def _setup_no_co_channel() -> Channel:
    spec_db = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content=(FIXTURES_DIR / "thermdata").read_text(),
        moldata_content=(FIXTURES_DIR / "moldata").read_text(),
    )
    mech_db = SurfaceMechanism(
        species_database=spec_db,
        surface_site_density=2.09e-9,
        mechanism_file_content=(FIXTURES_DIR / "NOH2mech").read_text(),
    )
    parameters = ChannelParameters(
        basics=ChannelBasics(ngrid=30, zmax=0.03, rmax=6.2083e-04),
        inlet=ChannelInlet(
            T0=626.184529875,
            u0=1.908479174114705,
            p=1e5,
            molefracs={
                "O2": 0.0,
                "CO": 0.0024963140625833,
                "CO2": 0.0,
                "NO": 0.0024312556781666,
                "NO2": 3.19680191666667e-06,
                "N2O": 0.0,
                "N2": "*",
            },
        ),
        sections=[
            ChannelSection(
                wall=ChannelWall(surfchem=True, adiabatic=False),
            )
        ],
        surface_model=SurfaceModelParameters(
            Fcatgeo=37.70300389,
            chemsurf=ChemsurfParams(
                hini=1e-8,
                time=0.05,
                aTol=1e-20,
                rTol=1e-4,
            ),
            random_pore=RandomPoreParams(
                zone={"thickness": 32e-6, "ngrid": 15},
                macro={"porosity": 0.22, "diameter": 1.45e-6},
                micro={"porosity": 0.25, "diameter": 18e-9},
                solver={"time": 1},
            ),
            eff_model=EffModelParams(
                threshold=1e-5,
                species=["O2", "CO", "CO2", "NO", "NO2", "N2O", "N2"],
            ),
        ),
        tprofile=ChannelTProfile(
            linear=[
                [0.0000, 625.3046219286576],
                [0.0005, 634.0429321193014],
                [0.0025, 641.0098238095709],
                [0.0045, 646.2863660356358],
                [0.0065, 649.4828178628668],
                [0.0085, 650.8378347464741],
                [0.0105, 651.4545596613559],
                [0.0125, 652.07303796583],
                [0.0145, 652.8156163827152],
                [0.0165, 653.570331050905],
                [0.0185, 654.2534836650215],
                [0.0205, 654.7996444004448],
                [0.0225, 655.1630867064091],
                [0.0245, 655.3294416923642],
                [0.0265, 655.2774680114605],
                [0.0285, 654.9747888315665],
                [0.0300, 654.4194755526823],
            ]
        ),
        solver=ChannelSolver(
            hini=1e-10, hmin=9.721988478121723e-21, hmax=1e-4, bulk="N2"
        ),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=False,
            file=1,
            copy=False,
            monitor=0,
            molefrac=True,
            minstep=3.2e-5,
        ),
    )
    return Channel(
        parameters=parameters, surface={"Pd": mech_db}, species_database=spec_db
    )


def _assert_local_drc_shape(drc: dict[str, dict[str, np.ndarray]], n_z: int) -> None:
    assert drc, "expected non-empty DRC result"
    for rate_key, columns in drc.items():
        assert "z" in columns, rate_key
        assert columns["z"].shape == (n_z,), rate_key
        value_cols = [k for k in columns if k != "z"]
        assert value_cols, rate_key
        for col in value_cols:
            assert columns[col].shape == (n_z,), f"{rate_key}/{col}"
        stacked = np.column_stack([columns[col] for col in value_cols])
        assert np.isfinite(stacked).any(), f"no finite DRC values for {rate_key}"


def test_local_kinetic_drc():
    channel = _setup_no_co_channel()
    n_z = 2
    drc = channel.local_kinetic_drc(
        number_of_axial_positions=n_z,
        run_driver_args={"hide_logs": True},
    )
    channel.cleanup()
    _assert_local_drc_shape(drc, n_z)


def test_local_thermodynamic_drc():
    channel = _setup_no_co_channel()
    n_z = 2
    drc = channel.local_thermodynamic_drc(
        number_of_axial_positions=n_z,
        run_driver_args={"hide_logs": True},
    )
    channel.cleanup()
    _assert_local_drc_shape(drc, n_z)
