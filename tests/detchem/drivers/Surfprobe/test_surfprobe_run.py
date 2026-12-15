import pandas as pd
import numpy as np
from copy import deepcopy

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters


def setup_surfprobe_driver():
    fixtures_dir = "examples/channel/NO-CO"

    moldata_content = open(f"{fixtures_dir}/moldata").read()

    # Load the species database and mechanism from fixture files
    spec_db = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content=open(f"{fixtures_dir}/thermdata").read(),
        moldata_content=open(f"{fixtures_dir}/moldata").read(),
    )
    mech_db = SurfaceMechanism(
        species_database=spec_db,
        surface_site_density=2.09e-9,
        mechanism_file_content=open(f"{fixtures_dir}/NOH2mech").read()
    )

    return Surfprobe(
        parameters=SurfprobeParameters(
            T=400.0,
            p="1.0d05",
            molefracs={"NO": 0.1, "CO": 0.9},
        ),
        surface={"Pd": mech_db},
        species_database=spec_db,
    )

def test_surfprobe_run():
    surfprobe = setup_surfprobe_driver()
    result = surfprobe.run(ignore_cache=True)
    print(f"Surfprobe run success: {result.success}, status: {result.status}, directory: {result.directory}")
    print(result.output.surface_fluxes)
    # surfprobe.cleanup()


EXPECTED_DRC_COLUMNS = ['rate_CO', 'rate_CO2', 'rate_N2', 'rate_N2O', 'rate_NO', 'rate_NO2', 'rate_O2']
def test_surfprobe_drc():
    surfprobe = setup_surfprobe_driver()
    drc_matrix = surfprobe.kinetic_drc(run_driver_args={"hide_logs": True})

    # Should parse into DataFrame without problems
    df_drc = pd.DataFrame(drc_matrix)

    assert list(df_drc.columns) == EXPECTED_DRC_COLUMNS
    assert df_drc.isnull().values.any() == False

def test_surfprobe_tdrc():
    surfprobe = setup_surfprobe_driver()
    tdrc_matrix = surfprobe.thermodynamic_drc(run_driver_args={"hide_logs":True})

    # Should parse into DataFrame without problems
    tdf_drc = pd.DataFrame(tdrc_matrix)
    print(tdf_drc)

    assert list(tdf_drc.columns) == EXPECTED_DRC_COLUMNS
    assert tdf_drc.isnull().values.any() == False

def test_surfprobe_drc_sweep():
    surfprobe = setup_surfprobe_driver()

    # Vary with temperature
    temperatures = np.linspace(273.15, 1273.15, 20)

    rate_CO_by_T = {}
    # Create a new surfprobe instance for every temperature and run .drc() with it.
    # Gather the results for the rate_CO column and plot against temperature
    for T in temperatures:
        surfprobe = deepcopy(surfprobe)
        surfprobe.parameters["T"] = T
        rate_CO_by_T[T] = surfprobe.kinetic_drc(run_driver_args={"hide_logs":True})["rate_CO"]
        surfprobe.cleanup()


def setup_surfprobe_driver_with_carrier():
    fixtures_dir = "examples/channel/NO-CO"

    spec_db = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content=open(f"{fixtures_dir}/thermdata").read(),
        moldata_content=open(f"{fixtures_dir}/moldata").read(),
    )
    mech_db = SurfaceMechanism(
        species_database=spec_db,
        surface_site_density=2.09e-9,
        mechanism_file_content=open(f"{fixtures_dir}/NOH2mech").read(),
    )

    return Surfprobe(
        parameters=SurfprobeParameters(
            T=400.0,
            p="1.0d05",
            molefracs={"NO": 0.05, "CO": 0.05, "O2": 0.0, "N2": 0.9},
        ),
        surface={"Pd": mech_db},
        species_database=spec_db,
    )


def test_surfprobe_reaction_order():
    surfprobe = setup_surfprobe_driver_with_carrier()
    orders = surfprobe.reaction_order(
        carrier_gas="N2",
        run_driver_args={"hide_logs": True},
    )
    df_orders = pd.DataFrame(orders)

    assert list(df_orders.columns) == EXPECTED_DRC_COLUMNS
    assert set(df_orders.index) == {"NO", "CO", "O2"}
    assert "N2" not in df_orders.index
    assert df_orders.loc["O2"].isna().all()
    assert df_orders.loc[["NO", "CO"]].notna().to_numpy().any()
