"""Tests for SurfaceMechanism._reaction_string_to_stoichiometry."""

from unittest.mock import Mock

import pytest

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism


def _bare_mechanism() -> SurfaceMechanism:
    return SurfaceMechanism(species_database=Mock(), surface_site_density=1.0)


def test_fixed_width_equation():
    mech = _bare_mechanism()
    # DETCHEM A8+A1 fixed-width (45 chars), as emitted by get_equation / mech files
    equation = "O2      +Pd(s)   +Pd(s)   >O(s)    +O(s)     "
    assert len(equation) == 45
    assert mech._reaction_string_to_stoichiometry(equation) == {
        "O2": -1,
        "Pd(s)": -2,
        "O(s)": 2,
    }


def test_spaced_equation_same_stoichiometry():
    mech = _bare_mechanism()
    spaced = "Pd(s) + Pd(s) + O2 > O(s) + O(s)"
    fixed = "O2      +Pd(s)   +Pd(s)   >O(s)    +O(s)     "
    assert mech._reaction_string_to_stoichiometry(spaced) == mech._reaction_string_to_stoichiometry(
        fixed
    )


def test_equals_raises():
    mech = _bare_mechanism()
    with pytest.raises(ValueError, match="="):
        mech._reaction_string_to_stoichiometry("CO(s) = Pd(s) + CO")


def test_species_name_longer_than_8_raises():
    mech = _bare_mechanism()
    with pytest.raises(ValueError, match="longer than 8"):
        mech._reaction_string_to_stoichiometry("TooLongSp + Pd(s) > CO(s)")


def test_missing_arrow_raises():
    mech = _bare_mechanism()
    with pytest.raises(ValueError, match="missing '>'"):
        mech._reaction_string_to_stoichiometry("Pd(s) + CO + CO(s)")
