from unittest.mock import MagicMock

import pytest

from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
)
from detchem.drivers.Channel.render_channel import parameters_to_application_nodes
from detchem.lib.detchem_node import stringify_detchem_node


def _minimal_parameters() -> ChannelParameters:
    return ChannelParameters(
        basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
        inlet=ChannelInlet(
            T0=300.0,
            u0=0.1,
            p=1e5,
            molefracs={"NO2": 0.1, "N2": "*"},
        ),
        sections=[
            ChannelSection(
                gaschem=False,
                wall=ChannelWall(surfchem=True),
            )
        ],
    )


def test_render_minimal_channel_shape() -> None:
    channel = Channel(parameters=_minimal_parameters(), species_database=MagicMock())
    name, content = channel._render_application_file()
    assert name == "channel.inp"
    assert content.startswith("{include species.inp}\n")
    assert "<CHANNEL>" in content
    assert "<BASICS>" in content
    assert "ngrid = 15" in content
    assert "<INLET>" in content
    assert "<MOLEFRAC>" in content
    assert "NO2 0.1" in content
    assert "N2 *" in content
    assert "surfchem = y" in content
    assert "gaschem = n" in content
    assert "<WALL>" in content


def test_render_injects_default_solver_and_output() -> None:
    channel = Channel(parameters=_minimal_parameters(), species_database=MagicMock())
    _, content = channel._render_application_file()
    assert "<SOLVER>" in content
    assert "hini = 1e-10" in content
    assert "hmax = 0.01" in content
    assert "<OUTPUT>" in content
    assert "outg = y" in content
    assert "outs = y" in content
    assert "outflux = y" in content
    assert "summary = y" in content
    assert "file = 1" in content
    assert "monitor = 1" in content
    assert "molefrac = y" in content


def test_render_keeps_explicit_solver_and_output() -> None:
    params = _minimal_parameters()
    params["solver"] = {"hini": 1e-8, "hmax": 1e-3}
    params["output"] = {"outg": False, "file": 2, "monitor": 0}
    channel = Channel(parameters=params, species_database=MagicMock())
    _, content = channel._render_application_file()
    assert "hini = 1e-08" in content
    assert "hmax = 0.001" in content
    assert "outg = n" in content
    assert "file = 2" in content
    assert "monitor = 0" in content
    # Defaults must not be forced on top of an explicit OUTPUT block.
    assert "outs = y" not in content
    assert "outflux = y" not in content
    assert "summary = y" not in content
    assert "molefrac = y" not in content


def test_multi_section_wall_inwall() -> None:
    params = _minimal_parameters()
    params["sections"] = [
        {
            "to": 0.05,
            "gaschem": False,
            "wall": {"surfchem": True},
            "inwall": {"surfchem": False, "boundary": True},
        },
        {
            "to": 0.1,
            "wall": {"surfchem": False},
        },
    ]
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert text.count("<SECTION>") == 2
    assert "<INWALL>" in text
    assert "boundary = y" in text


def test_linear_tprofile_bare_rows() -> None:
    params = _minimal_parameters()
    params["tprofile"] = {
        "adiabatic": False,
        "linear": [[0.0, 300.0], [0.1, 500.0]],
    }
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "<TPROFILE>" in text
    assert "<LINEAR>" in text
    assert "0.0 300.0" in text or "0.0 300" in text
    assert "0.1 500.0" in text or "0.1 500" in text
    assert "adiabatic = n" in text


def test_p_relax_rename() -> None:
    params = _minimal_parameters()
    params["solver"] = {"hini": 1e-10, "p_relax": 1e-10}
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "p relax = " in text
    assert "p_relax" not in text


def test_surface_model_before_channel() -> None:
    params = _minimal_parameters()
    params["surface_model"] = {
        "Fcatgeo": 20.0,
        "chemsurf": {"hini": 1e-8, "time": 0.05},
    }
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    surface_idx = text.index("<SURFACE-MODEL>")
    channel_idx = text.index("<CHANNEL>")
    assert surface_idx < channel_idx
    assert "<CHEMSURF>" in text
    assert "Fcatgeo = 20" in text or "Fcatgeo = 20.0" in text
    assert text.index("<CHEMSURF>") < text.index("Fcatgeo")


def test_channel_version_attribute() -> None:
    params = _minimal_parameters()
    params["Version"] = "2.0"
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "<CHANNEL Version=2.0>" in text
    assert "Version = " not in text


def test_mixed_diff_and_scalar_eff_model() -> None:
    params = _minimal_parameters()
    params["surface_model"] = {
        "chemsurf": {"hini": 1e-10, "time": 1.0},
        "Fcatgeo": 20.0,
        "mixed_diff": {
            "zone": {"ngrid": 10, "aspect": 1, "thickness": 1e-4},
            "porosity": 0.5,
            "tau": 3,
            "diameter": 4e-9,
            "solver": {"time": 10, "hini": 1e-4, "rtol": 1e-4, "atol": 1e-20},
        },
        "eff_model": "NO",
    }
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "<MIXED_DIFF>" in text
    assert "<ZONE>" in text
    assert "eff_model = NO" in text
    assert "<EFF_MODEL>" not in text


def test_custom_top_level_passthrough() -> None:
    params = {
        "basics": {"ngrid": 15, "zmax": 0.1, "rmax": 1e-3},
        "inlet": {"T0": 300.0, "u0": 0.1},
        "sections": [],
        "my_experimental_block": {"foo": 1},
    }
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "<MY_EXPERIMENTAL_BLOCK>" in text
    assert "foo = 1" in text


def test_channel_child_tags_canonical_order() -> None:
    params = {
        "inlet": {"T0": 300.0, "u0": 0.1},
        "tprofile": {"linear": [[0.0, 300.0], [0.1, 500.0]]},
        "basics": {"ngrid": 15, "zmax": 0.1, "rmax": 1e-3},
        "sections": [{"wall": {"surfchem": True}}],
        "output": {"outg": True, "summary": True},
        "solver": {"hini": 1e-10},
    }
    text = stringify_detchem_node(parameters_to_application_nodes(params))
    idx_basics = text.index("<BASICS>")
    idx_section = text.index("<SECTION>")
    idx_solver = text.index("<SOLVER>")
    idx_output = text.index("<OUTPUT>")
    idx_inlet = text.index("<INLET>")
    idx_tprofile = text.index("<TPROFILE>")
    assert idx_basics < idx_section < idx_solver < idx_output < idx_inlet < idx_tprofile


def test_render_raises_when_wall_mechanism_missing() -> None:
    params = _minimal_parameters()
    params["sections"] = [
        ChannelSection(wall=ChannelWall(surfchem=True, mechanism="Pt")),
    ]
    channel = Channel(
        parameters=params,
        surface={},
        species_database=MagicMock(),
        validate_parameters=True,
    )
    with pytest.raises(ValueError, match=r"sections\[0\]\.wall\.mechanism='Pt'"):
        channel._render_application_file()


def test_render_passes_when_wall_mechanism_exists() -> None:
    params = _minimal_parameters()
    params["sections"] = [
        ChannelSection(wall=ChannelWall(surfchem=True, mechanism="Pt")),
    ]
    channel = Channel(
        parameters=params,
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=True,
    )
    name, content = channel._render_application_file()
    assert name == "channel.inp"
    assert "mechanism = Pt" in content


def test_render_raises_when_inwall_mechanism_missing() -> None:
    params = _minimal_parameters()
    params["sections"] = [
        ChannelSection(
            wall=ChannelWall(surfchem=False),
            inwall=ChannelWall(surfchem=True, mechanism="Pd"),
        ),
    ]
    channel = Channel(
        parameters=params,
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=True,
    )
    with pytest.raises(ValueError, match=r"sections\[0\]\.inwall\.mechanism='Pd'"):
        channel._render_application_file()


def test_render_skips_mechanism_check_when_validate_disabled() -> None:
    params = _minimal_parameters()
    params["sections"] = [
        ChannelSection(wall=ChannelWall(surfchem=True, mechanism="Pt")),
    ]
    channel = Channel(
        parameters=params,
        surface={},
        species_database=MagicMock(),
        validate_parameters=False,
    )
    name, _ = channel._render_application_file()
    assert name == "channel.inp"
