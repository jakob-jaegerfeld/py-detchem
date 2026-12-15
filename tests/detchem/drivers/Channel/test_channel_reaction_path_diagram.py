"""Tests for Channel.reaction_path_diagram against NO-CO fixture output."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import graphviz
import pytest

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
    SurfaceModelParameters,
)
from detchem.drivers.Channel.ChannelOutput import ChannelOutput

NO_CO_DIR = Path(__file__).resolve().parents[4] / "examples" / "channel" / "NO-CO"


def _channel_with_no_co_chemistry() -> Channel:
    spec_db = SpeciesDatabase(
        surface_site="Pd(s)",
        thermdata_content=(NO_CO_DIR / "thermdata").read_text(),
        moldata_content=(NO_CO_DIR / "moldata").read_text(),
    )
    mech_db = SurfaceMechanism(
        species_database=spec_db,
        surface_site_density=2.09e-9,
        mechanism_file_content=(NO_CO_DIR / "NOH2mech").read_text(),
    )
    parameters = ChannelParameters(
        basics=ChannelBasics(ngrid=15, zmax=0.03, rmax=6.2083e-04),
        inlet=ChannelInlet(T0=626.0, u0=1.9, molefracs={"N2": "*"}),
        sections=[ChannelSection(wall=ChannelWall(surfchem=True))],
        surface_model=SurfaceModelParameters(Fcatgeo=37.70300389),
    )
    return Channel(
        parameters=parameters,
        surface={"Pd": mech_db},
        species_database=spec_db,
    )


def _node_labels(dot: graphviz.Digraph) -> set[str]:
    labels: set[str] = set()
    for line in dot.source.splitlines():
        if "label=" not in line or "->" in line:
            continue
        # node lines look like: 0 [label="N(s)"] or 1 [label=N2]
        start = line.index("label=") + len("label=")
        rest = line[start:]
        if rest.startswith('"'):
            labels.add(rest[1 : rest.index('"', 1)])
        else:
            labels.add(rest.split()[0].rstrip("]"))
    return labels


def test_channel_reaction_path_diagram_nitrogen():
    channel = _channel_with_no_co_chemistry()
    channel_result = MagicMock()
    channel_result.success = True
    channel_result.output = ChannelOutput(cwd=str(NO_CO_DIR))

    with patch.object(channel, "run", return_value=channel_result) as run_mock:
        dot = channel.reaction_path_diagram(element="N")

    run_mock.assert_called_once()
    assert isinstance(dot, graphviz.Digraph)
    assert "digraph reaction_path_diagram" in dot.source

    labels = _node_labels(dot)
    assert {"NO", "NO(s)", "N(s)", "N2(s)", "N2"}.issubset(labels)
    # Auto-scale: strongest net N flux edge is labeled 1
    assert 'label=" 1"' in dot.source
    assert "color=blue" in dot.source


def test_channel_reaction_path_diagram_requires_successful_run():
    channel = _channel_with_no_co_chemistry()
    channel_result = MagicMock()
    channel_result.success = False

    with patch.object(channel, "run", return_value=channel_result):
        with pytest.raises(ValueError, match="did not run successfully"):
            channel.reaction_path_diagram(element="N")
