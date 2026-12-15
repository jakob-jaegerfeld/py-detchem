from unittest.mock import MagicMock, patch

import numpy as np

from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
)


def _channel_params(*, with_p: bool) -> ChannelParameters:
    inlet: ChannelInlet = ChannelInlet(
        T0=300.0,
        u0=0.1,
        molefracs={"NO": 0.1, "N2": "*"},
    )
    if with_p:
        inlet["p"] = 1e5
    return ChannelParameters(
        basics=ChannelBasics(ngrid=15, zmax=0.1, rmax=1e-3),
        inlet=inlet,
        sections=[ChannelSection(wall=ChannelWall(surfchem=True))],
    )


def _fake_outflux() -> np.ndarray:
    return np.array(
        [(0.0, 400.0, 0.1, 0.9), (0.05, 500.0, 0.2, 0.8)],
        dtype=[("z", float), ("T", float), ("XNO", float), ("XN2", float)],
    )


def _fake_equil_row() -> np.ndarray:
    return np.array(
        [(500.0, 1e5, 0.15, 0.85)],
        dtype=[("T", float), ("p", float), ("XNO", float), ("XN2", float)],
    )


def _run_equil_capturing_instances(channel: Channel) -> list:
    outflux = _fake_outflux()
    channel_output = MagicMock()
    channel_output.outflux = outflux
    channel_result = MagicMock()
    channel_result.success = True
    channel_result.output = channel_output

    captured: list = []

    def fake_run_multiple(instances, run_driver_args=None):
        captured.extend(instances)
        results = []
        for _ in instances:
            r = MagicMock()
            r.success = True
            r.output.equil = _fake_equil_row()
            r.error_message = None
            results.append(r)
        return results

    with (
        patch.object(channel, "run", return_value=channel_result),
        patch(
            "detchem.drivers.Channel.ChannelDriver.run_multiple",
            side_effect=fake_run_multiple,
        ),
    ):
        channel.equil(number_of_axial_positions=2, cleanup=False)

    return captured


def test_equil_omits_p_when_inlet_pressure_absent() -> None:
    channel = Channel(
        parameters=_channel_params(with_p=False),
        species_database=MagicMock(),
    )
    captured = _run_equil_capturing_instances(channel)

    assert len(captured) == 2
    for equil in captured:
        assert "p" not in equil.parameters
        assert equil.parameters["const"] == ["T", "p"]


def test_equil_forwards_p_when_inlet_pressure_present() -> None:
    channel = Channel(
        parameters=_channel_params(with_p=True),
        species_database=MagicMock(),
    )
    captured = _run_equil_capturing_instances(channel)

    assert len(captured) == 2
    for equil in captured:
        assert equil.parameters["p"] == 1e5
