"""Apparent reaction orders via finite-difference partial-pressure perturbations."""

from typing import Dict

import numpy as np

from detchem.custom_types import NumericalUnityFraction, UnityFraction
from detchem.utils.validate_and_parse_unity_fraction import (
    validate_and_parse_unity_fraction,
)

# Default relative perturbation factor for partial pressure / mole fraction (1% increase)
_RELATIVE_PERTURBATION = 1.01


def reaction_order(
    rate_base: np.ndarray,  # shape (1, n_columns)
    rate_perturbed: np.ndarray,  # shape (n_perturbed, n_columns)
    relative_pressure_perturbation: float = _RELATIVE_PERTURBATION,
) -> np.ndarray:
    """Compute apparent reaction orders from base and perturbed rates.

    Order is ``((r+ - r) / r) / δ`` where ``δ = relative_pressure_perturbation - 1``,
    matching ``n_i = ∂ ln r / ∂ ln p_i`` for a relative pressure step of
    ``1 + δ``.

    Args:
        rate_base: Unperturbed rates with shape ``(1, n_columns)``.
        rate_perturbed: Perturbed rates with shape ``(n_perturbed, n_columns)``.
        relative_pressure_perturbation: Relative scale applied to the target
            partial pressure (default ``1.01`` for a 1% increase). ``δ`` is this
            value minus one.

    Returns:
        Reaction-order matrix with the same shape as ``rate_perturbed``. Entries
        are NaN when ``δ`` is zero or when the corresponding perturbed rate is
        non-finite.
    """
    delta = relative_pressure_perturbation - 1

    if delta == 0:
        print(
            "warning: relative_pressure_perturbation is 1.0, resulting in delta=0. "
            "returning nan for all reaction-order values."
        )
        return np.full(rate_perturbed.shape, np.nan, dtype=float)

    rel_change = (rate_perturbed - rate_base) / rate_base
    order_matrix = rel_change / delta

    order_matrix[~np.isfinite(rate_perturbed)] = np.nan
    order_matrix[~np.isfinite(np.broadcast_to(rate_base, rate_perturbed.shape))] = np.nan
    return order_matrix


def perturb_molefracs_with_carrier(
    molefracs: UnityFraction,
    carrier_gas: str,
    relative_perturbation: float = _RELATIVE_PERTURBATION,
) -> Dict[str, NumericalUnityFraction]:
    """Build mole-fraction maps with one species scaled against a carrier gas.

    For each target species ``i`` (not the carrier gas) with ``x_i > 0``::

        x_i' = x_i * relative_perturbation
        x_c' = x_c - (relative_perturbation - 1) * x_i
        x_j' = x_j  for j not in {i, c}

    Total pressure is left unchanged by the caller. The carrier gas is never a
    target species. Species with non-positive mole fraction are skipped.

    Args:
        molefracs: Gas mole fractions (must sum to 1; ``"*"`` filler allowed).
        carrier_gas: Diluent species that absorbs the opposite mole-fraction change.
        relative_perturbation: Multiplicative factor for the target mole fraction
            (default ``1.01``).

    Returns:
        Mapping from each target species name to the corresponding resolved
        (``NumericalUnityFraction``) mole-fraction dictionary.

    Raises:
        ValueError: If the carrier gas is missing, relative_perturbation is 1.0, or
            the carrier gas cannot absorb the requested change (``x_c' < 0``).
    """
    unity_fractions = validate_and_parse_unity_fraction(molefracs)

    if carrier_gas not in unity_fractions:
        raise ValueError(
            f"Carrier gas {carrier_gas!r} is not present in molefracs "
            f"{sorted(unity_fractions)}."
        )

    species_to_perturb = [
        name
        for name, value in unity_fractions.items()
        if name != carrier_gas and value > 0.0
    ]

    delta = relative_perturbation - 1.0
    if delta == 0.0:
        raise ValueError(
            "relative_perturbation must differ from 1.0 to define a pressure step."
        )

    X_carrier = unity_fractions[carrier_gas]
    perturbed_unity_fractions: Dict[str, NumericalUnityFraction] = {}

    for target_species in species_to_perturb:
        X_target = unity_fractions[target_species]

        X_carrier_new = X_carrier - delta * X_target
        if X_carrier_new < 0.0:
            raise ValueError(
                f"Carrier gas {carrier_gas!r} mole fraction {X_carrier} is too small to "
                f"absorb a relative perturbation of {relative_perturbation} on "
                f"{target_species!r} (x={X_target}); would yield x_carrier={X_carrier_new}."
            )

        new_molefracs = dict(unity_fractions)
        new_molefracs[target_species] = X_target * relative_perturbation
        new_molefracs[carrier_gas] = X_carrier_new
        # Re-validate sum-to-unity (guards floating-point drift)
        perturbed_unity_fractions[target_species] = validate_and_parse_unity_fraction(
            new_molefracs
        )

    return perturbed_unity_fractions
