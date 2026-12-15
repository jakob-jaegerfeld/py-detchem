import pytest

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase


def test_manual_surface_mechanism_has_no_metadata():
    species_database = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content="",
    )
    mechanism = SurfaceMechanism(
        species_database=species_database,
        surface_site_density=2.09e-9,
    )
    assert mechanism.metadata is None


def test_all_packaged_mechanisms_load():
    names = SurfaceMechanism.list()
    assert names
    assert names == tuple(sorted(names))

    for name in names:
        mechanism = SurfaceMechanism.load(name)
        assert mechanism.metadata is not None
        assert mechanism.metadata.id == name
        assert len(mechanism.reactions) > 0
        assert mechanism.as_surface_dict() == {mechanism.metadata.surface_name: mechanism}


def test_load_unknown_name_suggests_close_matches():
    available = SurfaceMechanism.list()
    assert available
    typo = available[0][:-1]
    with pytest.raises(ValueError, match=f"Unknown packaged mechanism '{typo}'"):
        SurfaceMechanism.load(typo)

    with pytest.raises(ValueError, match="Did you mean:"):
        SurfaceMechanism.load(typo)


def test_as_surface_dict_requires_metadata():
    species_database = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content="",
    )
    mechanism = SurfaceMechanism(
        species_database=species_database,
        surface_site_density=2.09e-9,
    )
    with pytest.raises(ValueError, match="catalog metadata"):
        mechanism.as_surface_dict()
