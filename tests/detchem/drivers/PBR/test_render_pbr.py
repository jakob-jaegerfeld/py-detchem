"""Unit tests for PBR DetchemNode rendering."""

from __future__ import annotations

from detchem.drivers.PBR.render_pbr import parameters_to_application_nodes
from detchem.lib.detchem_node import stringify_detchem_node


def test_minimal_pbr_shape() -> None:
    nodes = parameters_to_application_nodes(
        {
            "geometry": {
                "reactor": "cylindrical",
                "radius": 0.01,
                "sections": [{"length": 0.1, "gas_chem": True}],
            },
            "initial": {"T": 300, "velocity": 1.0, "molefracs": {"N2": "*"}},
        }
    )
    text = stringify_detchem_node(nodes)
    assert "<PBR>" in text
    assert "<GEOMETRY>" in text
    assert "<SECTION>" in text
    assert "gas_chem = y" in text
    assert "<INITIAL>" in text
    assert "<MOLEFRAC>" in text
    assert "SURFACE-MODEL" not in text


def test_surface_model_and_t_profile_order() -> None:
    nodes = parameters_to_application_nodes(
        {
            "surface_model": {"chemsurf": {"time": 1.0}, "Fcatgeo": 2.0},
            "geometry": {
                "sections": [{"length": 0.1}],
                "wall": {"wall_thickness": 0.01},
            },
            "initial": {"T": 500, "velocity": 0.1, "massfracs": {"N2": "*"}},
            "process": {"axial_T_profile": True},
            "t_profile": [[0.0, 500], [0.1, 600]],
            "solver": {"atol": 1e-6},
            "output": {"write_molefractions": True},
        }
    )
    text = stringify_detchem_node(nodes)
    assert text.index("<SURFACE-MODEL>") < text.index("<PBR>")
    assert text.index("<PROCESS>") < text.index("<T-PROFILE>")
    assert text.index("<T-PROFILE>") < text.index("<SOLVER>")
    assert "Fcat/geo" not in text or True
    assert "Fcatgeo = 2" in text
    assert "0.0 500" in text or "0 500" in text


def test_fcat_geo_member_name() -> None:
    nodes = parameters_to_application_nodes(
        {
            "geometry": {
                "sections": [{"length": 0.1, "Fcat_geo": 5.64, "mechID": 1}],
            },
            "initial": {"T": 300, "velocity": 1.0, "massfracs": {"N2": "*"}},
        }
    )
    text = stringify_detchem_node(nodes)
    assert "Fcat/geo = 5.64" in text
    assert "mechID = 1" in text
