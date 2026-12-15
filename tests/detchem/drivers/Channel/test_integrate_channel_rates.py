"""Tests for integrate_channel_rates against ChannelOutput.rates."""

from pathlib import Path

from detchem.drivers.Channel.ChannelOutput import ChannelOutput
from detchem.drivers.Channel.integrate_channel_rates import integrate_channel_rates

NO_CO_DIR = Path(__file__).resolve().parents[4] / "examples" / "channel" / "NO-CO"


def test_integrate_channel_rates_from_parsed_output():
    rates = ChannelOutput(cwd=str(NO_CO_DIR)).rates
    reaction_names = [n for n in rates.dtype.names if n not in ("z", "eta")]

    integrated = integrate_channel_rates(
        rates,
        Fcatgeo=37.70300389,
        radius=6.2083e-04,
    )

    assert set(integrated) == set(reaction_names)
    assert all(isinstance(v, float) for v in integrated.values())
