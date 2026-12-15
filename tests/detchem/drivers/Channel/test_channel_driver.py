from pathlib import Path

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.drivers.Channel.ChannelDriver import RandomPoreParams
from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
)

_FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_channel_driver_render_input_files():
    parameters = ChannelParameters(
        basics=ChannelBasics(ngrid=30, zmax=0.032, rmax=6.2196e-4),
        inlet=ChannelInlet(T0=373.0, u0=2.267, p=1e5, molefracs={"NO": 0.1, "N2": "*"}),
        sections=[
            ChannelSection(
                gaschem=False,
                wall=ChannelWall(surfchem=True, mechanism="Pd",adiabatic=True),
            )
        ],
        solver={"hini": 1e-8, "hmin": 1e-20, "hmax": 1e-4},
        output={"outg": True, "outs": True, "outflux": True, "summary": True, "file": 1, "copy": False, "monitor": 0, "molefrac": True, "minstep": 5e-6},

    #              < RANDOM_PORE >
    #              tau = 3
    #                    < ZONE >
    #                    thickness = 32.
    # d - 06
    # ngrid = 15
    #         < / ZONE >
    #             < MACRO >
    #             porosity = 0.30
    # diameter = 2.9
    # d - 6
    # < / MACRO >
    #     < MICRO >
    #     porosity = 0.250
    # diameter = 1.1
    # d - 8
    # < / MICRO >
    #     < SOLVER >
    #     time = 1
    #            < / SOLVER >
    #                < / RANDOM_PORE >
    #                    < EFF_MODEL >
    #                    O2
    # CO
    # CO2
    # H2
    # H2O
    # NO
    # CH4
    # NO2
    # N2O
    # NH3
    # N2
    # threshold = 1e-5
    #             < / EFF_MODEL >
                    surface_model={
                        "Fcatgeo":22,
                        "chemsurf":{"time":0.1, "hini":1e-8, "aTol":1e-20, "rTol":1e-4},
                        "random_pore": RandomPoreParams(
                            zone={"thickness": 0.032, "ngrid": 15},
                            macro={"porosity": 0.30, "diameter": 2.9e-6},
                            micro={"porosity": 0.250, "diameter": 1.1e-8},
                            solver={"time": 1}),
                        "eff_model":{"species":["O2","CO","CO2","H2","H2O","NO","CH4","NO2","N2O","NH3","N2"], "threshold": 1e-5}
                    }
    )

    spec_db = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content=(_FIXTURES / "thermdata").read_text(),
        moldata_content=(_FIXTURES / "moldata").read_text(),
    )

    surface_mechanism = SurfaceMechanism(
        species_database=spec_db,
        surface_site_density=2.09e-9,
        mechanism_file_content=(_FIXTURES / "surface_mechanism").read_text(),
    )


    channel = Channel(
        parameters=parameters,
        surface={"Pd": surface_mechanism},
        species_database=spec_db,
        validate_parameters=True
    )

    # for file_name, file_content in channel.render_input_files():
    #     print(f"File: {file_name}\nContent:\n{file_content}\n{'-'*40}")
    res = channel.run()
    print(res.success)
    print(res.logs.stderr)
    # print(res.output.outg)

if __name__ == "__main__":
    test_channel_driver_render_input_files()
    print("Test passed.")
