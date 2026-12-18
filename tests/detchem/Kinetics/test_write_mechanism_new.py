"""Tests for SurfaceMechanism.write_mechanism_new."""

import re

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism, SurfaceReactionEntry
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase, SpeciesDatabaseEntry


def test_write_mechanism_new_emits_cov_for_packaged_mech():
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    text = mech.write_mechanism_new()

    assert "<REACTION>" in text or "<STICK>" in text
    assert "<COV>" in text
    assert "epsilon=" in text
    assert "[J/mol]" in text


def test_write_mechanism_new_uses_spaced_equations():
    mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
    text = mech.write_mechanism_new()

    # Legacy fixed-width joins operator to the next species without a blank.
    assert not re.search(r"\+[A-Za-z(]", text)
    assert not re.search(r">[A-Za-z(]", text)
    assert " + " in text
    assert " > " in text


def test_get_equation_freeform_roundtrip():
    db = SpeciesDatabase(surface_site="Ni")
    for name, phase, elements in (
        ("Ni", "S", {"Ni": 1}),
        ("H2", "G", {"H": 2}),
        ("H-Ni", "S", {"H": 1, "Ni": 1}),
    ):
        db.species[name] = SpeciesDatabaseEntry(
            name=name,
            elements=elements,
            phase=phase,
            t_low=300.0,
            t_high=5000.0,
            t_jump=1000.0,
            nasa_high=[3.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            nasa_low=[3.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            sigma=1 if phase == "S" else 0,
        )
    mech = SurfaceMechanism(species_database=db, surface_site_density=1e-9)
    rxn = SurfaceReactionEntry(
        stoichiometry={"Ni": -2, "H2": -1, "H-Ni": 2},
        kinetics={"A": 1.0, "beta": 0.0, "Ea": 0.0},
        reaction_type="Arrhenius",
        parent=mech,
    )
    freeform = rxn.get_equation_freeform()
    assert freeform == "Ni + Ni + H2 > H-Ni + H-Ni"
    assert mech._reaction_string_to_stoichiometry(freeform) == {
        "Ni": -2,
        "H2": -1,
        "H-Ni": 2,
    }
