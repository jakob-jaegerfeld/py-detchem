"""Tests for shared SURFACE-MODEL rendering and default CHEMSURF injection."""

from __future__ import annotations

from unittest.mock import MagicMock

from detchem.drivers.Channel import Channel, ChannelBasics, ChannelInlet, ChannelParameters, ChannelSection, ChannelWall
from detchem.drivers.PBR import PBR, PBRGeometry, PBRInitial, PBRParameters, PBRSection
from detchem.drivers.Surfprobe import Surfprobe, SurfprobeParameters
from detchem.drivers.shared.render_surface_model import (
    DEFAULT_SURFACE_MODEL,
    ensure_default_surface_model,
    render_surface_model_node,
)
from detchem.lib.detchem_node import stringify_detchem_node


def test_ensure_default_injects_when_missing() -> None:
    params = ensure_default_surface_model({"T": 300}, inject=True)
    assert params["surface_model"] == DEFAULT_SURFACE_MODEL


def test_ensure_default_skips_when_present() -> None:
    existing = {"chemsurf": {"time": 10.0}, "Fcatgeo": 2}
    params = ensure_default_surface_model({"surface_model": existing}, inject=True)
    assert params["surface_model"] is existing


def test_ensure_default_fills_missing_chemsurf_in_partial_surface_model() -> None:
    params = ensure_default_surface_model(
        {"surface_model": {"Fcatgeo": 40}},
        inject=True,
    )
    assert params["surface_model"]["Fcatgeo"] == 40
    assert params["surface_model"]["chemsurf"] == DEFAULT_SURFACE_MODEL["chemsurf"]


def test_ensure_default_noop_without_inject() -> None:
    params = ensure_default_surface_model({}, inject=False)
    assert "surface_model" not in params


def test_render_surface_model_yes_no_and_order() -> None:
    node = render_surface_model_node(
        {
            "Fcatgeo": 1,
            "eff_model": {"species": ["CO"], "threshold": 1e-6},
            "chemsurf": {"time": 1.0, "analytical": False, "write_file": True},
            "mixed_diff": {"porosity": 0.5},
        }
    )
    text = stringify_detchem_node([node])
    assert text.index("<CHEMSURF>") < text.index("Fcatgeo")
    assert text.index("Fcatgeo") < text.index("<MIXED_DIFF>")
    assert text.index("<MIXED_DIFF>") < text.index("<EFF_MODEL>")
    assert "analytical = no" in text
    assert "write_file = yes" in text
    assert "CO" in text


def test_channel_injects_default_surface_model_when_surface_present() -> None:
    channel = Channel(
        parameters=ChannelParameters(
            basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
            inlet=ChannelInlet(T0=300.0, u0=0.1, p=1e5, molefracs={"N2": "*"}),
            sections=[ChannelSection(wall=ChannelWall(surfchem=True))],
        ),
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=False,
    )
    _name, content = channel._render_application_file()
    assert "<SURFACE-MODEL>" in content
    assert "<CHEMSURF>" in content
    assert "time = 1.0" in content or "time = 1" in content
    assert "Fcatgeo = 1" in content


def test_channel_skips_default_without_surface() -> None:
    channel = Channel(
        parameters=ChannelParameters(
            basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
            inlet=ChannelInlet(T0=300.0, u0=0.1, p=1e5, molefracs={"N2": "*"}),
            sections=[ChannelSection(wall=ChannelWall(surfchem=False))],
        ),
        surface={},
        species_database=MagicMock(),
        validate_parameters=False,
    )
    _name, content = channel._render_application_file()
    assert "<SURFACE-MODEL>" not in content


def test_pbr_injects_default_surface_model_when_surface_present() -> None:
    pbr = PBR(
        parameters=PBRParameters(
            geometry=PBRGeometry(sections=[PBRSection(length=0.1)]),
            initial=PBRInitial(T=300, velocity=1.0, molefracs={"N2": "*"}),
        ),
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=False,
    )
    _name, content = pbr._render_application_file()
    assert "<SURFACE-MODEL>" in content
    assert "<CHEMSURF>" in content


def test_surfprobe_injects_default_surface_model_when_omitted() -> None:
    surfprobe = Surfprobe(
        parameters=SurfprobeParameters(
            T=1200.0,
            p=1e5,
            molefracs={"N2": "*"},
        ),
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=True,
    )
    _name, content = surfprobe._render_application_file()
    assert "<SURFACE-MODEL>" in content
    assert "<CHEMSURF>" in content
    assert "time = 1.0" in content or "time = 1" in content
    assert "Fcatgeo = 1" in content


def test_surfprobe_keeps_explicit_surface_model() -> None:
    surfprobe = Surfprobe(
        parameters=SurfprobeParameters(
            surface_model={"Fcatgeo": 3, "chemsurf": {"time": 50}},
            T=1200.0,
            p=1e5,
            molefracs={"N2": "*"},
        ),
        surface={"Pt": MagicMock()},
        species_database=MagicMock(),
        validate_parameters=False,
    )
    _name, content = surfprobe._render_application_file()
    assert "Fcatgeo = 3" in content
    assert "time = 50" in content
