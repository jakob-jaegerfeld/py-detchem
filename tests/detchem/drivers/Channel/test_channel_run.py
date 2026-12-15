from copy import deepcopy

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.drivers.Channel.ChannelDriver import ChemsurfParams, RandomPoreParams, EffModelParams, ChannelOutput
from detchem.drivers.utils.run_multiple import run_multiple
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
    MixedDiffParams,
    SurfaceModelParameters,
)
import numpy as np


def assert_profiles_equal(actual, desired, rtol=1e-4, atol=1e-5):
    """
    Asserts that two structured numpy arrays with potentially different
    resolutions are equal by interpolating 'actual' onto 'desired's grid.
    """

    # Identify the independent variable (assume it's the first column, e.g., 'z')
    x_col = actual.dtype.names[0]

    x_actual = actual[x_col]
    x_desired = desired[x_col]

    # Verify both cover the same domain bounds roughly
    assert np.isclose(x_actual[0], x_desired[0], atol=1e-4), "Start bounds differ"
    assert np.isclose(x_actual[-1], x_desired[-1], atol=1e-4), "End bounds differ"

    # Compare each dependent variable column
    for name in actual.dtype.names[1:]:
        # Interpolate the actual values onto the desired (fixture) grid
        actual_interp = np.interp(x_desired, x_actual, actual[name])

        np.testing.assert_allclose(
            actual_interp,
            desired[name],
            rtol=rtol,
            atol=atol,
            err_msg=f"Profile mismatch found in column '{name}'"
        )



def test_channel_run():
    fixtures_dir = "examples/channel/NO-CO"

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

    # Define the channel parameters for the test
    parameters = ChannelParameters(
        basics=ChannelBasics(ngrid=30, zmax=0.03, rmax=6.2083e-04),
        inlet=ChannelInlet(
            T0=626.184529875, u0=1.908479174114705, p=1e5,
            molefracs={
             'O2':0.0,
             'CO':0.0024963140625833,
             'CO2':0.0,
             'NO':0.0024312556781666,
             'NO2':3.19680191666667e-06,
             'N2O':0.0,
             'N2':'*'
        }),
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
                rTol=1e-4
            ),
            # mixed_diff=Mi,
            random_pore=RandomPoreParams(
                zone={"thickness": 32e-6, "ngrid": 15},
                macro={"porosity": 0.22, "diameter": 1.45e-6},
                micro={"porosity": 0.25, "diameter": 18e-9},
                solver={'time': 1},
            ),
            # Scalar form ``eff_model="NO"`` (examples) or ``<EFF_MODEL>`` species list.
            eff_model=EffModelParams(
                threshold=1e-5,
                species=[
                    'O2',
                    'CO',
                    'CO2',
                    'NO',
                    'NO2',
                    'N2O',
                    'N2',
                ]
            ),
        ),
        tprofile=ChannelTProfile(linear=[
            [0.0000,625.3046219286576],
            [0.0005,634.0429321193014],
            [0.0025,641.0098238095709],
            [0.0045,646.2863660356358],
            [0.0065,649.4828178628668],
            [0.0085,650.8378347464741],
            [0.0105,651.4545596613559],
            [0.0125,652.07303796583],
            [0.0145,652.8156163827152],
            [0.0165,653.570331050905],
            [0.0185,654.2534836650215],
            [0.0205,654.7996444004448],
            [0.0225,655.1630867064091],
            [0.0245,655.3294416923642],
            [0.0265,655.2774680114605],
            [0.0285,654.9747888315665],
            [0.0300,654.4194755526823],
        ]),
        solver=ChannelSolver(hini=1e-10, hmin=9.721988478121723e-21, hmax=1e-4, bulk='N2'),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=False,
            file=1,
            copy=False,
            monitor=0,
            molefrac=True,
            minstep=3.2e-5
        ),
    )


    # Run the channel simulation with generated input files
    channel = Channel(parameters=parameters, surface={"Pd": mech_db}, species_database=spec_db)
    result = channel.run(ignore_cache=True)

    assert result.success is True

    # Load both the fixture and test output and compare them
    fixture_outflux = ChannelOutput(cwd=fixtures_dir).outflux
    test_outflux = result.output.outflux

    # Compare the profiles using the custom assertion function
    # dtype (shape of the numpy structured array) are allowed to differ
    assert_profiles_equal(test_outflux, fixture_outflux, rtol=1e-5, atol=1.5e-2)


    print(channel.result.directory)
    channel.cleanup()


    # Run multiple simulations in parallel
    parameters1 = deepcopy(parameters)
    channel1 = Channel(parameters=parameters1, surface={"Pd": mech_db}, species_database=spec_db)

    parameters2 = deepcopy(parameters)
    parameters2["inlet"]["u0"] = parameters2["inlet"]["u0"] * 0.5  # Increase inlet velocity for the second simulation
    channel2 = Channel(parameters=parameters2, surface={"Pd": mech_db}, species_database=spec_db)


    parameters3 = deepcopy(parameters)
    parameters3["inlet"]["u0"] = parameters3["inlet"]["u0"] * 0.25  # Increase inlet velocity for the third simulation
    channel3 = Channel(parameters=parameters3, surface={"Pd": mech_db}, species_database=spec_db)

    drivers: list[Channel] = [channel1, channel2, channel3]
    for channel in drivers:
        print(channel.compute_hash())

    run_multiple(
        drivers=drivers,
        max_cores=2,
        run_driver_args={
            "ignore_cache": True
        },
    )


    for driver in drivers:
        if driver.result.success is True:
            print(f"Simulation {driver.result.directory} completed successfully.")
        else:
            print(f"Simulation {driver.result.directory} failed with error: {driver.result.error_message}")
        driver.cleanup()


if __name__ == "__main__":
    test_channel_run()