from copy import deepcopy
from typing import Literal, Dict

import numpy as np
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.DETCHEM_GLOBALS import Constants


# Default relative perturbation factor for kinetic parameters (1% increase)
_RELATIVE_PERTURBATION = 1.01

def drc(
        rate_base: np.ndarray, # shape (1, n_columns)
        rate_perturbed: np.ndarray, # shape (n_perturbed, n_columns)
        relative_parameter_perturbation = _RELATIVE_PERTURBATION,
) -> np.ndarray:
    """Compute the degree of rate control (DRC) from base and perturbed rates.

    DRC is ``((r+ - r) / r) / δ`` where ``δ = relative_parameter_perturbation - 1``.

    References:
        Campbell, C. T., 2017, https://doi.org/10.1021/acscatal.7b00115

    Args:
        rate_base: Unperturbed rates with shape ``(1, n_columns)``.
        rate_perturbed: Perturbed rates with shape ``(n_perturbed, n_columns)``.
        relative_parameter_perturbation: Relative scale applied to the kinetic
            parameter (default ``1.01`` for a 1% increase). ``δ`` is this value
            minus one.

    Returns:
        DRC matrix with the same shape as ``rate_perturbed``. Entries are NaN
        when ``δ`` is zero or when the corresponding perturbed rate is
        non-finite.

    Examples:
        >>> rate_base = np.array([[1.0, 2.0, 3.0]])
        >>> rate_perturbed = np.array([[1.01, 2.02, 3.03], [1.02, 2.04, 3.06]])
        >>> drc(rate_base, rate_perturbed, 1.01)
        array([[1., 1., 1.],
               [2., 2., 2.]])
    """
    delta = relative_parameter_perturbation - 1

    if delta == 0:
        print("warning: relative_parameter_perturbation is 1.0, resulting in delta=0. returning nan for all drc values.")
        return np.full(rate_perturbed.shape, np.nan, dtype=float)

    # Broadcast rate_base of shape (1, n_columns) across rate_perturbed of shape (n_perturbed, n_columns)
    rel_change = (rate_perturbed - rate_base) / rate_base
    drc_matrix = rel_change / delta

    # Ensure non-finite perturbed rates also become NaN
    drc_matrix[~np.isfinite(rate_perturbed)] = np.nan
    return drc_matrix

def perturb_kinetic_parameters(mechanism: SurfaceMechanism, relative_perturbation: float = _RELATIVE_PERTURBATION) -> Dict[str, SurfaceMechanism]:
    """Build mechanisms with one forward reaction's kinetics scaled at a time.

    For each forward reaction, creates a deep copy of ``mechanism`` and multiplies
    the kinetic prefactor of that reaction and its reverse by
    ``relative_perturbation`` (``S0`` for Stick, ``A`` for Arrhenius).

    Args:
        mechanism: Surface mechanism to perturb.
        relative_perturbation: Multiplicative factor applied to forward and
            reverse kinetic prefactors (default ``1.01``).

    Returns:
        Mapping from each forward reaction equation string to the corresponding
        perturbed ``SurfaceMechanism``.
    """
    # Each fwd reaction will get a perturbed mechanism
    mechanisms: Dict[str, SurfaceMechanism] = {}

    # Get the indices of the forward reactions in the mechanism for later use, so we can access the forward and reverse reactions in the new mechanisms by index
    fwd_reactions,_ = mechanism.separate_fwd_and_rev_reactions()
    fwd_reaction_indices = [mechanism.get_reaction_index(fwd_reaction.stoichiometry) for fwd_reaction in fwd_reactions]

    for rxn_index in fwd_reaction_indices:
        new_mechanism = deepcopy(mechanism)

        # Access reactions on the new mechanism using the index of the forward reaction
        fwd_reaction = new_mechanism.reactions[rxn_index]
        rev_reaction = new_mechanism.get_reverse_reaction(fwd_reaction)

        # Perturb the forward and backward rate constants by the same factor
        for rxn in [fwd_reaction, rev_reaction]:
            if rxn is None:
                # Unreachable
                raise ValueError(f"Could not find reverse reaction for {fwd_reaction.get_equation()} in the mechanism.")
            if rxn.reaction_type == "Stick":
                rxn.kinetics["S0"] *= relative_perturbation
            elif rxn.reaction_type == "Arrhenius":
                rxn.kinetics["A"] *= relative_perturbation

        mechanisms[fwd_reaction.get_equation()] = new_mechanism

    return mechanisms



_DELTA_H = -10
def tdrc(
    rate_base: np.ndarray,  # shape (1, n_columns)
    rate_perturbed: np.ndarray,  # shape (n_perturbed, n_columns)
    delta_h: float = _DELTA_H, # J/mol
    temperature: float = Constants.T_std, # K
) -> np.ndarray:
    """Compute the thermodynamic degree of rate control (TDRC).

    TDRC is ``((r+ - r) / r) * (-R * T / ΔH)``, matching a finite-difference
    estimate with enthalpy perturbation ``delta_h``.

    References:
        Campbell, C. T., 2017, https://doi.org/10.1021/acscatal.7b00115

    Args:
        rate_base: Unperturbed rates with shape ``(1, n_columns)``.
        rate_perturbed: Perturbed rates with shape ``(n_perturbed, n_columns)``.
        delta_h: Absolute enthalpy perturbation in J/mol (default ``-10``).
        temperature: Temperature in K used in the TDRC scaling (default
            standard temperature).

    Returns:
        TDRC matrix with the same shape as ``rate_perturbed``. Entries are NaN
        when ``delta_h`` is zero, ``temperature`` is not positive, or when base
        or perturbed rates are non-finite.

    Examples:
        >>> rate_base = np.array([[1.0, 2.0, 3.0]])
        >>> rate_perturbed = np.array([[1.01, 2.02, 3.03], [1.02, 2.04, 3.06]])
        >>> tdrc(rate_base, rate_perturbed, delta_h=-10.0, temperature=298.15)
    """
    if delta_h == 0 or temperature <= 0:
        print(
            "warning: delta_h is 0 J/mol or temperature <= 0 K. "
            "Returning nan for all tdrc values."
        )
        return np.full(rate_perturbed.shape, np.nan, dtype=float)

    tdrc_matrix = ((rate_perturbed - rate_base) / rate_base) * (-(Constants.R * temperature) / delta_h)

    tdrc_matrix[~np.isfinite(rate_perturbed) | ~np.isfinite(rate_base)] = np.nan
    return tdrc_matrix

def perturb_thermo_parameters(mechanism: SurfaceMechanism, mode: Literal["adsorbates","all"] = "adsorbates", absolute_perturbation: float = _DELTA_H, temperature: float = Constants.T_std) -> Dict[str, SurfaceMechanism]:
    """Build mechanisms with one species' formation enthalpy shifted at a time.

    For each selected species (excluding the surface site), creates a deep copy
    of ``mechanism``, adds ``absolute_perturbation`` to that species' formation
    enthalpy at ``temperature``, and subtracts ``|ν| · absolute_perturbation``
    from ``Ea`` of every reaction where the species is a reactant (stoichiometric
    coefficient ``ν < 0``).

    Args:
        mechanism: Surface mechanism to perturb.
        mode: Species set to perturb. ``"adsorbates"`` uses surface species
            only; ``"all"`` uses every species in the database (surface site
            always excluded).
        absolute_perturbation: Enthalpy shift in J/mol applied to formation
            enthalpy and subtracted ``|ν|`` times from reactant ``Ea``
            (default ``-10``).
        temperature: Temperature in K at which formation enthalpy is read and
            updated (default standard temperature).

    Returns:
        Mapping from each perturbed species name to the corresponding
        perturbed ``SurfaceMechanism``.
    """
    # Each selected species will get a perturbed mechanism
    mechanisms: Dict[str, SurfaceMechanism] = {}

    species_names_to_perturb = []
    if mode == "adsorbates":
        species_names_to_perturb = [spec.name for spec in mechanism.species_database.get_surface_species()]
    elif mode == "all":
        species_names_to_perturb = [spec.name for spec in mechanism.species_database.species.values()]
    species_names_to_perturb.remove(mechanism.species_database.surface_site)

    for spec_name in species_names_to_perturb:
        new_mechanism = deepcopy(mechanism)

        # Perturb the formation enthalpy of the species by an absolute J/mol shift
        spec = new_mechanism.species_database.get_species(spec_name)
        hf = spec.get_hf(temperature)
        spec.update_hf(hf + absolute_perturbation, temperature)

        # Update the activation energies of all reactions where the species is a reactant
        for rxn in new_mechanism.reactions:
            coeff = rxn.stoichiometry.get(spec_name, 0)
            if coeff < 0:
                rxn.kinetics["Ea"] -= abs(coeff) * absolute_perturbation

        mechanisms[spec_name] = new_mechanism

    return mechanisms

if __name__ == "__main__":
    base_rate = np.array([[1.0, 2.0, 3.0]], dtype=np.float64)
    perturbed_rates = np.array([[1.01, 2.02, 3.03], [1.02, 2.04, 3.06]], dtype=np.float64)
    drc_values = drc(base_rate, perturbed_rates, 1.01)
    print("DRC values:\n", drc_values)
