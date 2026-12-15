"""Unit tests for apparent reaction-order helpers."""

import numpy as np
import pytest

from detchem.sensitivities.reaction_order import (
    perturb_molefracs_with_carrier,
    reaction_order,
)


def test_reaction_order_finite_difference():
    rate_base = np.array([[1.0, 2.0, 3.0]])
    rate_perturbed = np.array([[1.01, 2.02, 3.03], [1.02, 2.04, 3.06]])
    orders = reaction_order(rate_base, rate_perturbed, relative_pressure_perturbation=1.01)
    np.testing.assert_allclose(orders, [[1.0, 1.0, 1.0], [2.0, 2.0, 2.0]])


def test_perturb_molefracs_with_carrier_exchange():
    molefracs = {"NO": 0.1, "CO": 0.2, "N2": 0.7}
    perturbed = perturb_molefracs_with_carrier(
        molefracs, carrier_gas="N2", relative_perturbation=1.01
    )
    assert "NO" in perturbed
    assert "CO" in perturbed
    assert "N2" not in perturbed
    new = perturbed["NO"]
    assert new["NO"] == pytest.approx(0.101)
    assert new["CO"] == pytest.approx(0.2)
    assert new["N2"] == pytest.approx(0.699)
    assert sum(new.values()) == pytest.approx(1.0)


def test_perturb_molefracs_defaults_exclude_carrier_and_zeros():
    molefracs = {"NO": 0.1, "CO": 0.0, "N2": 0.9}
    perturbed = perturb_molefracs_with_carrier(molefracs, carrier_gas="N2")
    assert list(perturbed) == ["NO"]
    assert "N2" not in perturbed
    assert "CO" not in perturbed


def test_perturb_molefracs_rejects_insufficient_carrier():
    with pytest.raises(ValueError, match="too small"):
        perturb_molefracs_with_carrier(
            {"NO": 0.99, "N2": 0.01},
            carrier_gas="N2",
            relative_perturbation=1.05,
        )
