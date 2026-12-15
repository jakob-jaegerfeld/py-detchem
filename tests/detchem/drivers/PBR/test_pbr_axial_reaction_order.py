"""Smoke tests for PBR axial apparent reaction orders.

Uses the packaged CO methanation mechanism (same chemistry as the PBR
axial DRC tests).
"""

import numpy as np

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.drivers.PBR import (
    ChemsurfParams,
    PBR,
    PBRGeometry,
    PBRInitial,
    PBROutputParams,
    PBRParameters,
    PBRProcess,
    PBRSection,
    PBRSolver,
    SurfaceModelParameters,
)

temp = 673.15


def _setup_methanation_pbr() -> PBR:
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    parameters = PBRParameters(
        surface_model=SurfaceModelParameters(
            Fcatgeo=20,
            chemsurf=ChemsurfParams(
                hini=1e-10,
                time=1.0,
                aTol=1e-20,
                rTol=1e-4,
            ),
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=6.2083e-04,
            sections=[
                PBRSection(
                    length=0.03,
                    wall_temp=temp,
                    surf_chem=True,
                    gas_chem=False,
                    particle_geometry="spherical",
                    particle_diameter=3e-4,
                    porosity=0.4,
                    particle_therm_conductivity=0.3,
                    area_to_volume_ratio=6000,
                ),
            ],
        ),
        initial=PBRInitial(
            T=temp,
            velocity=2,
            P=1e5,
            molefracs={"CO": 0.1, "H2": 0.3, "AR": "*"},
        ),
        process=PBRProcess(
            isothermal=True,
            adiabatic=False,
            mass_transfer=False,
        ),
        solver=PBRSolver(
            h=1e-12,
            atol=1e-8,
            rtol=1e-6,
            IPos=1,
            hmax=1e-4,
        ),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
            write_coverages=True,
        ),
    )
    return PBR(
        parameters=parameters,
        surface=mech.as_surface_dict(),
        species_database=mech.species_database,
    )


def test_axial_reaction_order():
    pbr = _setup_methanation_pbr()
    n_z = 5
    orders = pbr.axial_reaction_order(
        carrier_gas="AR",
        number_of_axial_positions=n_z,
        run_driver_args={"hide_logs": True},
    )
    pbr.cleanup()

    assert orders, "expected non-empty reaction-order result"
    any_finite = False
    for rate_key, columns in orders.items():
        assert "z" in columns, rate_key
        assert columns["z"].shape == (n_z,), rate_key
        assert "AR" not in columns, rate_key
        value_cols = [k for k in columns if k != "z"]
        assert value_cols, rate_key
        assert "CO" in value_cols or "H2" in value_cols, rate_key
        stacked = np.column_stack([columns[col] for col in value_cols])
        # Species absent from the feed (e.g. rate_O2) can be all-NaN.
        if np.isfinite(stacked).any():
            any_finite = True

    assert any_finite, "no finite reaction-order values for any rate"

    # Product species appear as columns (NaN at inlet where x_i=0; finite downstream).
    assert "rate_CH4" in orders
    ch4_cols = orders["rate_CH4"]
    assert "CH4" in ch4_cols or "H2O" in ch4_cols
    product_key = "CH4" if "CH4" in ch4_cols else "H2O"
    product = ch4_cols[product_key]
    assert product.shape == (n_z,)
    assert np.isnan(product[0]) or np.isfinite(product).any()
    assert np.isfinite(product).any(), f"expected finite {product_key} order somewhere along the bed"
