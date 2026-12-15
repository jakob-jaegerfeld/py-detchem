import numpy as np
from scipy.integrate import trapezoid

from detchem.lib.parse_csv import IParsedCSV


def integrate_channel_rates(
    rates: IParsedCSV,
    Fcatgeo: float,
    radius: float,
) -> dict[str, float]:
    """Axially integrate channel rate profiles.

    Parameters
    ----------
    rates:
        Structured array from ``ChannelOutput.rates`` (columns ``z``, reactions, ``eta``).
    Fcatgeo:
        Catalytic surface area factor.
    radius:
        Channel radius [m].

    Returns
    -------
    dict[str, float]
        Integrated rate per reaction, keyed by the reaction equation column names.
    """
    cat_perimeter = 2.0 * np.pi * radius * Fcatgeo
    z_array = rates["z"]
    if rates.dtype.names is not None and "eta" in rates.dtype.names:
        eta_array = rates["eta"]
    else:
        eta_array = np.ones_like(z_array)

    integrated_rates: dict[str, float] = {}
    for name in rates.dtype.names:
        if name in ("z", "eta"):
            continue
        integrated_rates[name] = float(
            trapezoid(x=z_array, y=rates[name] * eta_array * cat_perimeter)
        )
    return integrated_rates
