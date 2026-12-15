"""Tests for SurfaceMechanism.check_validity."""

from detchem.DETCHEM_GLOBALS import Constants
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism, SurfaceReactionEntry
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase, SpeciesDatabaseEntry


def _nasa_coeffs(a1: float = 3.5, a6: float = 0.0, a7: float = 10.0) -> list[float]:
    """Flat NASA a1..a7 with continuous identical low/high polys."""
    return [a1, 0.0, 0.0, 0.0, 0.0, a6, a7]


def _minimal_valid_mechanism() -> SurfaceMechanism:
    """Two surface species + gas H; adsorption pair with thermo-consistent reverse."""
    db = SpeciesDatabase(surface_site="Pt(s)")
    coeffs = _nasa_coeffs()
    db.species["H"] = SpeciesDatabaseEntry(
        name="H",
        elements={"H": 1},
        phase="G",
        t_low=300.0,
        t_high=5000.0,
        t_jump=1000.0,
        nasa_high=coeffs,
        nasa_low=coeffs,
        sigma=0,
    )
    db.species["Pt(s)"] = SpeciesDatabaseEntry(
        name="Pt(s)",
        elements={"Pt": 1},
        phase="S",
        t_low=300.0,
        t_high=5000.0,
        t_jump=1000.0,
        nasa_high=coeffs,
        nasa_low=coeffs,
        sigma=1,
    )
    db.species["H(s)"] = SpeciesDatabaseEntry(
        name="H(s)",
        elements={"H": 1, "Pt": 1},
        phase="S",
        t_low=300.0,
        t_high=5000.0,
        t_jump=1000.0,
        nasa_high=_nasa_coeffs(a1=3.5, a6=-10.0, a7=5.0),
        nasa_low=_nasa_coeffs(a1=3.5, a6=-10.0, a7=5.0),
        sigma=1,
    )

    mech = SurfaceMechanism(species_database=db, surface_site_density=2.72e-9)
    fwd = SurfaceReactionEntry(
        stoichiometry={"H": -1, "Pt(s)": -1, "H(s)": 1},
        reaction_type="Arrhenius",
        kinetics={"A": 1.0e13, "beta": 0.0, "Ea": 0.0},
        parent=mech,
    )
    rev = SurfaceReactionEntry(
        stoichiometry={"H": 1, "Pt(s)": 1, "H(s)": -1},
        reaction_type="Arrhenius",
        kinetics={"A": 1.0e13, "beta": 0.0, "Ea": 0.0},
        parent=mech,
    )
    mech.add_reaction(fwd)
    mech.add_reaction(rev)
    rev.recompute_arrhenius_via_regression(update_self=True)
    return mech


def test_check_validity_returns_bool_on_packaged_mechanism():
    mech = SurfaceMechanism.load("H2_O2_Pd_1996")
    result = mech.check_validity()
    assert isinstance(result, bool)


def test_check_validity_passes_minimal_consistent_mechanism():
    mech = _minimal_valid_mechanism()
    assert mech.check_validity() is True


def test_check_validity_detects_missing_reverse_without_raising():
    mech = _minimal_valid_mechanism()
    mech.reactions.pop()  # drop reverse
    assert mech.check_validity() is False


def test_check_validity_detects_nonpositive_entropy_without_raising():
    mech = _minimal_valid_mechanism()
    mech.species_database.species["H"].update_s(-1.0, T=Constants.T_std)
    assert mech.check_validity() is False
