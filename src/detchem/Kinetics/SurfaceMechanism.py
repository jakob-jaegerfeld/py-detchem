import math
import re
import numpy as np
import logging
from math import pi
from dataclasses import dataclass
from typing import List, Dict, Tuple

from detchem.custom_types import Stoichiometry, UnityFraction, NumericalUnityFraction
from detchem.DETCHEM_GLOBALS import Constants
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabaseEntry, SpeciesDatabase
from detchem.utils.validate_and_parse_unity_fraction import validate_and_parse_unity_fraction
from detchem.mechanisms._catalog import load_pack
from detchem.Kinetics.check_surface_mechanism_validity import check_surface_mechanism_validity
from detchem.lib.detchem_node import DetchemNode, stringify_detchem_node


@dataclass(frozen=True)
class SurfaceMechanismMetadata:
    """Catalog metadata for a packaged surface mechanism."""
    id: str
    surface_name: str
    surface_site: str
    surface_site_density: float
    author: str
    doi: str


class SurfaceReactionEntry:
    def __init__(self, stoichiometry: Stoichiometry, reaction_type: str,
                 kinetics: Dict[str, float], parent: "SurfaceMechanism"):
        self.stoichiometry = stoichiometry  # {species: coeff}, negative for reactants
        self.reaction_type = reaction_type  # 'Arrhenius' or 'Stick'
        self.kinetics = kinetics            # Contains A or S0, beta, Ea
        self.coverage_dep_rxn_orders: Dict[str, float] = {} # Can be added via add_coverage_dependency
        self.parent = parent

    def __str__(self) -> str:
        lines = [
            "---SurfaceReactionEntry---",
            f"Reaction equation: {self.get_equation()}",
            f"Reaction type: {self.reaction_type}",
            "Kinetic parameters:",
            f"\tS0 = {self.kinetics['S0']:.3E}" if self.reaction_type == 'Stick' else f"\tA = {self.kinetics['A']:.3E}",
            f"\tbeta = {self.kinetics['beta']:.3f}",
            f"\tEa = {self.kinetics.get('Ea', 0.0) * 1e-3:.3f}e3 J/mol",
            f"Coverage dependency: {self.coverage_dep_rxn_orders if self.coverage_dep_rxn_orders else None}",
        ]
        return "\n".join(lines)

    def reactants(self) -> Stoichiometry:
        """Returns stoichiometry dictionary for reactant species."""
        return {s: c for s, c in self.stoichiometry.items() if c < 0}

    def products(self) -> Stoichiometry:
        """Returns stoichiometry dictionary for product species."""
        return {s: c for s, c in self.stoichiometry.items() if c > 0}

    def calculate_arrhenius_from_stick(self) -> Dict[str,float]:
        """Converts sticking coefficient to Arrhenius A factor using kinetic theory."""
        if self.reaction_type != 'Stick':
            raise ValueError("Reaction is not a sticking reaction.")

        gas_phase_reactant = None
        number_of_required_sites = 0
        for spec, coeff in self.stoichiometry.items():
            if coeff < 0:  # Reactant
                sp = self.parent.species_database.get_species(spec)
                if sp.phase == 'G':
                    gas_phase_reactant = spec
                if sp.phase == 'S':
                    number_of_required_sites += abs(coeff)
        if gas_phase_reactant is None:
            raise ValueError("No gas-phase reactant found for sticking reaction.")

        M_g = self.parent.species_database.get_molecular_weight(gas_phase_reactant)
        gamma = self.parent.surface_site_density
        S0 = self.kinetics.get('S0')
        R_cgs = Constants.R * 1e7  # Convert J to erg

        return {
            'A': (S0 / (gamma ** number_of_required_sites)) * (R_cgs / (2 * pi * M_g)) ** 0.5,
            'beta':0.5 + self.kinetics.get('beta', 0.0),  # Adjust beta for sticking
            'Ea': self.kinetics.get('Ea', 0.0)
        }

    def _stick_reaction_rate(
        self,
        T: float,
        coverages: NumericalUnityFraction,
        mole_fractions: NumericalUnityFraction,
        p: float,
        motz_wise: bool = False,
    ) -> float:
        """DETCHEM eqs. 2.75-2.76. Rate in mol/(cm^2 s). Surface species enter as coverages only."""
        if self.reaction_type != 'Stick':
            raise ValueError("Reaction is not a sticking reaction.")

        gas_phase_reactant = None
        for spec, coeff in self.reactants().items():
            sp = self.parent.species_database.get_species(spec)
            if sp.phase == 'G':
                if gas_phase_reactant is not None:
                    raise ValueError("Sticking reaction has more than one gas-phase reactant.")
                gas_phase_reactant = spec
        if gas_phase_reactant is None:
            raise ValueError("No gas-phase reactant found for sticking reaction.")
        if gas_phase_reactant not in mole_fractions:
            raise ValueError(f"Required mole fraction of species '{gas_phase_reactant}' not provided for sticking rate.")

        S0 = self.kinetics.get('S0')
        beta = self.kinetics.get('beta', 0.0)
        Ea = self.kinetics.get('Ea', 0.0)
        s_eff = S0 * (T ** beta) * math.exp(-Ea / (Constants.R * T))

        for spec, coeff in self.reactants().items():
            sp = self.parent.species_database.get_species(spec)
            if sp.phase != 'S':
                continue
            if spec not in coverages:
                raise ValueError(f"Required coverage of species '{spec}' not provided for sticking rate.")
            mu = self.coverage_dep_rxn_orders.get(spec, 0.0)
            s_eff *= coverages[spec] ** (abs(coeff) + mu)

        if motz_wise:
            s_eff = s_eff / (1.0 - 0.5 * s_eff)

        gas_species = self.parent.species_database.get_species(gas_phase_reactant)
        c_gas = gas_species.concentration_mol_cm3(mole_fractions[gas_phase_reactant], T, p)
        M_g = self.parent.species_database.get_molecular_weight(gas_phase_reactant)
        R_cgs = Constants.R * 1e7
        hertz_knudsen = math.sqrt((R_cgs * T) / (2.0 * pi * M_g))
        return s_eff * hertz_knudsen * c_gas

    def change_to_arrhenius(self):
        """Converts this reaction to Arrhenius form if it's currently a sticking reaction."""
        if self.reaction_type == 'Stick':
            arrhenius_kinetics = self.calculate_arrhenius_from_stick()
            self.kinetics = arrhenius_kinetics
            self.reaction_type = 'Arrhenius'

    def F_cp(self, T = 298.15) -> float:
        return math.prod([
            (self.parent.species_database.get_species(spec).c_i_std(self.parent.surface_site_density, T))**stoich
            for spec, stoich in self.stoichiometry.items()
        ])

    # def rate_constant(self, T = 298.15, coverages: UnityFraction | None  = None ) -> float:
    #     coverages: UnityFraction = coverages or {} # Prevent mutable default argument {} in function signature
    #
    #     if self.reaction_type == 'Arrhenius':
    #         arrhenius_parameters = self.kinetics
    #     elif self.reaction_type == 'Stick':
    #         arrhenius_parameters = self.calculate_arrhenius_from_stick()
    #     else:
    #         raise ValueError("Unknown reaction type for rate constant retrieval.")
    #
    #     # If coverage dependencies are provided, adjust the rate constant accordingly
    #     coverage_factor = 1.0
    #     for reactant_name, coeff in self.reactants().items():
    #         reactant: SpeciesDatabaseEntry = self.parent.species_database.get_species(reactant_name) # Target species for coverage dependency
    #         for influencer, epsilon in reactant.coverage_dep_hf.items():
    #             if influencer not in coverages:
    #                 raise ValueError(f"Required surface coverage of species '{influencer}' not provided for coverage-dependent rate calculation.")
    #             coverage_factor *= math.exp(abs(coeff) * epsilon * coverages.get(influencer, 0.0) / (Constants.R * T))
    #
    #     return arrhenius_parameters['A'] * (T ** arrhenius_parameters.get('beta', 0.0)) * math.exp(-arrhenius_parameters['Ea'] / (Constants.R * T)) * coverage_factor

    # def reaction_rate(self, T, coverages: UnityFraction, mole_fractions: UnityFraction, p: float) -> float:
    #     """
    #     Surface reaction rate in mol/(cm^2 s).
    #
    #     Gas-phase mole fractions are converted to mol/cm^3 at pressure p (Pa).
    #     Surface coverages use the standard-state site concentration c_i_std.
    #
    #     Does not not take into account washcoat models which would modify the reaction rate.
    #     """
    #     mole_fractions = validate_and_parse_unity_fraction(mole_fractions)
    #     coverages = validate_and_parse_unity_fraction(coverages)
    #     if self.reaction_type == 'Stick':
    #         return self._stick_reaction_rate(T, coverages, mole_fractions, p)
    #     k = self.rate_constant(T, coverages)
    #     conc_product = 1.0
    #     for spec, coeff in self.reactants().items():
    #         sp: SpeciesDatabaseEntry = self.parent.species_database.get_species(spec)
    #         if spec not in (coverages if sp.phase == 'S' else mole_fractions):
    #             kind = 'coverage' if sp.phase == 'S' else 'mole fraction'
    #             raise ValueError(f"Required {kind} of species '{spec}' not provided for surface rate calculation.")
    #         if sp.phase == 'S':
    #             c_i = sp.c_i_std(self.parent.surface_site_density, T) * coverages.get(spec, 0.0)
    #         else:
    #             c_i = sp.concentration_mol_cm3(mole_fractions.get(spec, 0.0), T, p)
    #         conc_product *= c_i ** abs(coeff)
    #     return k * conc_product

    def thermodynamically_consistent_reverse_rate_constant(self, T: float) -> float:
        """
        Calculates the reverse rate constant using forward kinetics and thermodynamics.
        Base units are cm, s and mol.
        """
        R = Constants.R

        # Extract Forward Kinetics
        fwd_kinetics = self.get_arrhenius_kinetics()
        A_f = fwd_kinetics['A']
        beta_f = fwd_kinetics.get('beta', 0.0)
        Ea_f = fwd_kinetics['Ea']

        # Forward rate at T
        kf = A_f * (T ** beta_f) * math.exp(-Ea_f / (R * T))

        # Equilibrium constant at T: K_c = K_p * F_cp
        delta_G_fwd = self.parent.species_database.get_reaction_gibbs(self.stoichiometry, T)
        K_p = math.exp(-delta_G_fwd / (R * T))
        K_c = K_p * self.F_cp(T)

        # Reverse rate at T
        kr_reverse = kf / K_c
        return kr_reverse

    def add_coverage_dependency(self, species_name: str, epsilon: float | None = None, mu: float | None = None):
        """Adds a coverage dependency to the species entry."""
        # if epsilon is None and mu is None:
        #     raise ValueError("At least one of epsilon or mu must be provided for coverage dependency.")
        # if not hasattr(self, 'coverage_deps'):
        #     self.coverage_deps = {}
        # if species_name not in self.coverage_deps:
        #     self.coverage_deps[species_name] = {}
        # self.coverage_deps[species_name]['species'] = species_name
        # self.coverage_deps[species_name]['mu'] = mu if mu is not None else 0
        # self.coverage_deps[species_name]['epsilon'] = epsilon if epsilon is not None else 0
        if epsilon is not None:
            # Register the dependency on the participant species itself
            try:
                sp: SpeciesDatabaseEntry = self.parent.species_database.get_species(species_name)
                # Assuming the dependency targets itself unless specified otherwise,
                # or mapping to all surface species in this reaction.
                # Here we map it directly to the interacting species definition.
                sp.coverage_dep_hf[species_name] = epsilon
            except ValueError:
                raise ValueError(f"Species '{species_name}' not found in the species database for coverage dependency.")

        if mu is not None:
            if not hasattr(self, 'coverage_dep_rxn_orders'):
                self.coverage_dep_rxn_orders = {}
            self.coverage_dep_rxn_orders[species_name] = mu

    def recompute_arrhenius_via_regression(self, T_min = 300, T_max = 1000, num_pts=100, update_self = True):
        """
            !INFO FOR THE DOCS: The forward reaction is not reaction on which this method is called, but the reaction with the same stoichiometry but reversed.
            For each temperature in the specified range, calculates the reverse rate constant using forward kinetics and thermodynamics,
            then performs linear regression on ln(k) vs 1/T to extract new Arrhenius parameters for the reverse reaction.
            The underlying equation is ln(k_r) = ln(k_f) + delta_G(T)/(R*T) - ln(F_cp(T)),
            where delta_G(T) is the Gibbs free energy change of the reaction at temperature T, and F_cp(T) is the concentration factor at temperature T.
            Parameter matching of the form ln(k_r) = ln(A) + beta*ln(T) - Ea/(R*T) is then performed to extract the new Arrhenius parameters A, beta, and Ea for the reverse reaction.
            because the entire right side of the  equation ln(k_f) + delta_G(T)/(R*T) - ln(F_cp(T)) can also be expressed in the form y(T) = a + b*ln(T) + c*(1/T).
            The new Arrhenius parameters are then stored in the reaction entry, replacing any existing kinetics.
            The implemented method is derived from Detchem Adjust 5. One major difference is, that Adjust 5 assumes the heat capacity cp to be constant with respect to temperature
            while this method uses the T-dependent cp from the NASA polynomials.
        :param T_min: Lower bound of temperature range for regression (K)
        :param T_max: Upper bound of temperature range for regression (K)
        :param num_pts: Number of temperature points to sample between T_min and T_max for regression
        :return: {A: float, beta: float, Ea: float} - The new Arrhenius parameters for the reaction
        """
        # 1. Setup range and constants
        T_range = np.linspace(T_min, T_max, num_pts)
        ln_T = np.log(T_range)
        inv_RT = -1.0 / (Constants.R * T_range)

        # 1. Forward kinetics
        inverse_rxn = next(r for r in self.parent.reactions if r.stoichiometry == {s: -c for s, c in self.stoichiometry.items()})
        inv_kin = inverse_rxn.get_arrhenius_kinetics()
        ln_k_inv = np.log(inv_kin['A']) + inv_kin.get('beta', 0.0) * ln_T + inv_kin['Ea'] * inv_RT

        # 2. Vectorized Thermochemistry
        delta_G_over_RT = np.zeros_like(T_range)
        ln_Fcp = np.zeros_like(T_range)

        for spec, coeff in self.stoichiometry.items():
            sp = self.parent.species_database.get_species(spec)
            # These now return arrays because T_rng is an array
            G_spec = sp.get_hf(T_range) - T_range * sp.get_s(T_range)
            delta_G_over_RT += coeff * (G_spec / (Constants.R * T_range))

            # Vectorized ln(c_i_std)
            if sp.phase == 'G':
                ln_ci = np.log(101325.0 / (Constants.R * 1e6)) - ln_T
            else:
                ln_ci = np.log(self.parent.surface_site_density / sp.sigma)
            ln_Fcp += coeff * ln_ci

        # 3. Linear Regression
        y = ln_k_inv - delta_G_over_RT + ln_Fcp
        X = np.column_stack([np.ones_like(T_range), ln_T, inv_RT])
        coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)

        res = {'A': float(np.exp(coeffs[0])), 'beta': float(coeffs[1]), 'Ea': float(coeffs[2])}
        if update_self:
            self.reaction_type, self.kinetics = 'Arrhenius', res
        return res

    def recompute_arrhenius_from_forward_and_thermodynamics(self, T = 298.15, update_self = False) -> Dict[str, float]:
        """
            Calculates the reverse Arrhenius parameters directly from the forward reaction's Arrhenius parameters and the reaction thermodynamics at a single temperature.
            For detailed explanation of the underlying equations and assumptions, see `recompute_arrhenius_via_regression`.
            This method is a simplified version that uses a single temperature point to estimate the reverse Arrhenius parameters, which may be less accurate but computationally cheaper than performing regression over a range of temperatures.
            This method does not update the reaction entry by default, but can do so if `update_self` is set to True.
        :param self:
        :param T:
        :param update_self:
        :return:
        """
        # Find foward reaction (same stoichiometry but irreversible)
        forward_rxn: SurfaceReactionEntry | None = None
        for rxn in self.parent.reactions:
            reverse_stoich = {s: -c for s, c in self.stoichiometry.items()}
            if rxn.stoichiometry == reverse_stoich:
                forward_rxn = rxn
                break
        if forward_rxn is None:
            raise ValueError("Forward reaction not found for Arrhenius conversion.")

        R = Constants.R

        forward_arrhenius = forward_rxn.get_arrhenius_kinetics()
        A_f = forward_arrhenius['A']
        beta_f = forward_arrhenius.get('beta', 0.0)
        Ea_f = forward_arrhenius['Ea']

        F_cp_fwd = forward_rxn.F_cp(T)

        thermodynamics = {}
        for spec,coeff in forward_rxn.stoichiometry.items():
            thermodynamics[spec] = {
                'v': coeff,
                'H': self.parent.species_database.get_species(spec).get_hf(T),
                'S': self.parent.species_database.get_species(spec).get_s(T),
                'Cp': self.parent.species_database.get_species(spec).get_cp(T)
            }


        A_r = A_f / F_cp_fwd * math.exp(sum([
            vals['v'] * ((vals['Cp'] - vals['S'] - (vals['Cp'] * math.log(T)))) / R
            for spec, vals in thermodynamics.items()
        ]))
        beta_r = beta_f + sum([vals['v'] * (vals['Cp'] / R) for spec, vals in thermodynamics.items()])
        Ea_r = Ea_f - sum([vals['v'] * (vals['H'] - vals['Cp'] * T) for spec, vals in thermodynamics.items()])

        recomputed_kinetics = {
                'A': A_r,
                'beta': beta_r,
                'Ea': Ea_r
        }

        if update_self:
            self.reaction_type = 'Arrhenius'
            self.kinetics = recomputed_kinetics

        return recomputed_kinetics

    def get_arrhenius_kinetics(self) -> Dict[str, float]:
        if self.reaction_type == 'Arrhenius':
            return self.kinetics
        elif self.reaction_type == 'Stick':
            return self.calculate_arrhenius_from_stick()
        else:
            raise ValueError("Unknown reaction type for kinetics retrieval.")

    def get_activation_enthalpy(self) -> float:
        return self.get_arrhenius_kinetics()['Ea']
    def get_activation_entropy(self, T: float) -> float:
        """
        Returns the activation entropy for the reaction at a given temperature in J/(mol*K).
        Assumes that the pre-exponential factor A is related to the activation entropy via transition state theory with
        a transmission coefficient of 1 and a standard state concentration of 1 mol/cm^3 for gas-phase species and the surface site density for surface species.
        :param T: Temperature at which to evaluate the activation entropy (K)
        :return: Activation entropy (J/(mol*K))
        TODO: This method is untested
        """
        A = self.get_arrhenius_kinetics()['A']

        # 1. Calculate the product of standard concentrations for all reactants
        prod_c_std = 1.0
        for spec, coeff in self.stoichiometry.items():
            if coeff < 0:  # Reactant
                sp = self.parent.species_database.get_species(spec)
                c_std = sp.c_i_std(self.parent.surface_site_density, T)
                # Multiply by c_std for each molecule of the reactant
                prod_c_std *= (c_std ** abs(coeff))

        # 2. Transition state standard state (assumes TS occupies surface sites like a typical adsorbate)
        c_ts_std = self.parent.surface_site_density

        # 3. Generalized A_0 derived from Transition State Theory
        A_0 = (Constants.k_b * T / Constants.h) * (c_ts_std / prod_c_std)

        return Constants.R * math.log(A / A_0)

    def get_activation_gibbs_energy(self, T: float) -> float:
        """
        Returns the activation Gibbs energy for the reaction at a given temperature in J/mol.
        :param T: Temperature at which to evaluate the activation Gibbs energy (K)
        :return: Activation Gibbs energy (J/mol)
        """
        return self.get_activation_enthalpy() - T * self.get_activation_entropy(T)

    def get_equation(self) -> str:
        # Build the Equation String (45 characters: 5 blocks of A8+A1)
        equation_blocks = []

        # Expand reactants and products based on stoichiometric coefficients
        reac_list = []
        for spec, coeff in self.stoichiometry.items():
            if coeff < 0: reac_list.extend([spec] * abs(int(coeff)))

        prod_list = []
        for spec, coeff in self.stoichiometry.items():
            if coeff > 0: prod_list.extend([spec] * int(coeff))

        # Main separator: '>' for irreversible reactions
        main_sep = ">" # We do not allow '=' because the reverse kinetics would ignore cov.deps (this is detchem internal logic)

        # Assign separators to reactant blocks
        for i, spec in enumerate(reac_list):
            sep = "+" if i < len(reac_list) - 1 else main_sep
            equation_blocks.append((spec, sep))

        # Assign separators to product blocks
        for i, spec in enumerate(prod_list):
            sep = "+" if i < len(prod_list) - 1 else " "
            equation_blocks.append((spec, sep))

        # Build the fixed-width 45-char equation part
        eq_str = ""
        for i in range(5):
            if i < len(equation_blocks):
                spec, sep = equation_blocks[i]
                eq_str += f"{spec:<8}{sep}"
            else:
                eq_str += " " * 9

        return eq_str

    def get_equation_freeform(self) -> str:
        """Space-separated reaction string for free-form DETCHEM input (manual §3.7)."""
        reac_list = []
        for spec, coeff in self.stoichiometry.items():
            if coeff < 0:
                reac_list.extend([spec] * abs(int(coeff)))

        prod_list = []
        for spec, coeff in self.stoichiometry.items():
            if coeff > 0:
                prod_list.extend([spec] * int(coeff))

        # Irreversible '>' only (same policy as get_equation / legacy writer).
        return " + ".join(reac_list) + " > " + " + ".join(prod_list)

    def get_reaction_enthalpy(self, T: float) -> float:
        return self.parent.species_database.get_reaction_enthalpy(self.stoichiometry, T)

    def get_reaction_entropy(self, T: float) -> float:
        return self.parent.species_database.get_reaction_entropy(self.stoichiometry, T)

    def get_reaction_gibbs_energy(self, T: float) -> float:
        return self.parent.species_database.get_reaction_gibbs(self.stoichiometry, T)


# Half ULP of DETCHEM `$` epsilon formatted as .3F kJ/mol, expressed in J/mol.
_COV_DEP_ROUNDING_TOL_J = 0.5
# Drop coverage deps smaller than 0.5 kJ/mol when ignore_small_cov_deps is set.
_COV_DEP_SMALL_KJ = 0.5
_COV_DEP_SMALL_J = _COV_DEP_SMALL_KJ * 1e3


def _solve_cov_dep_activation_energies_to_formation_enthalpies(parsed_cov_lines, ignore_small_cov_deps: bool):
    """
    Invert DETCHEM reaction-level coverage barriers ($) into species formation-enthalpy
    coverage deps (J/mol).

    Strategy:
    1. Build equations only for explicitly present `$` lines (no missing→0 fill).
    2. Solve pure/single-surface-reactant steps exactly.
    3. Propagate into multi-reactant equations; if still underdetermined, assign the
       residual sparsely (prefer self-coverage, else first reactant).
    4. Return Chebyshev residual ||Ax-b||_∞ in J/mol for consistency checking.
    """
    if not parsed_cov_lines:
        return {}, 0.0

    equations = []
    pair_to_idx = {}

    for entry in parsed_cov_lines:
        if not entry['cov_dep_activation_energies']:
            continue

        rxn = entry['reaction']
        species_db = rxn.parent.species_database
        surface_site = species_db.surface_site

        surf_reactants = [
            (s, coeff) for s, coeff in rxn.stoichiometry.items()
            if coeff < 0
            and species_db.get_species(s).phase == 'S'
            and s != surface_site
        ]

        if not surf_reactants:
            continue

        for effector, eps_val in entry['cov_dep_activation_energies'].items():
            equations.append({
                'surf_reactants': surf_reactants,
                'effector': effector,
                'eps': eps_val,
            })
            for target, _ in surf_reactants:
                pair = (target, effector)
                if pair not in pair_to_idx:
                    pair_to_idx[pair] = len(pair_to_idx)

    num_vars = len(pair_to_idx)
    num_eqs = len(equations)

    if num_vars == 0 or num_eqs == 0:
        return {}, 0.0

    A = np.zeros((num_eqs, num_vars), dtype=float)
    b = np.zeros(num_eqs, dtype=float)
    for row_idx, eq in enumerate(equations):
        for target, stoich in eq['surf_reactants']:
            A[row_idx, pair_to_idx[(target, eq['effector'])]] = -stoich
        b[row_idx] = eq['eps']

    x_sol = np.zeros(num_vars, dtype=float)
    determined = np.zeros(num_vars, dtype=bool)

    def _set_var(var_idx: int, value: float) -> None:
        if determined[var_idx]:
            return
        x_sol[var_idx] = value
        determined[var_idx] = True

    # 1. Exact pure-step isolation (single distinct surface reactant species)
    for eq in equations:
        if len(eq['surf_reactants']) != 1:
            continue
        target, stoich = eq['surf_reactants'][0]
        var_idx = pair_to_idx[(target, eq['effector'])]
        _set_var(var_idx, eq['eps'] / (-stoich))

    # 2. Propagate into multi-reactant equations; repeat until no progress
    changed = True
    while changed:
        changed = False
        for eq in equations:
            free = []
            known_contrib = 0.0
            for target, stoich in eq['surf_reactants']:
                var_idx = pair_to_idx[(target, eq['effector'])]
                coeff = -stoich
                if determined[var_idx]:
                    known_contrib += coeff * x_sol[var_idx]
                else:
                    free.append((var_idx, coeff, target))
            if len(free) != 1:
                continue
            var_idx, coeff, _ = free[0]
            _set_var(var_idx, (eq['eps'] - known_contrib) / coeff)
            changed = True

    # 3. Sparse assignment for still-underdetermined multi-reactant equations
    for eq in equations:
        free = []
        known_contrib = 0.0
        for target, stoich in eq['surf_reactants']:
            var_idx = pair_to_idx[(target, eq['effector'])]
            coeff = -stoich
            if determined[var_idx]:
                known_contrib += coeff * x_sol[var_idx]
            else:
                free.append((var_idx, coeff, target))
        if not free:
            continue
        residual = eq['eps'] - known_contrib
        if abs(residual) < 1e-12 and all(c == free[0][1] for _, c, _ in free):
            for var_idx, _, _ in free:
                _set_var(var_idx, 0.0)
            continue

        effector = eq['effector']
        # Prefer self-coverage target, else first reactant in equation order.
        preferred = next((item for item in free if item[2] == effector), free[0])
        pref_idx, pref_coeff, _ = preferred
        for var_idx, _, _ in free:
            if var_idx == pref_idx:
                _set_var(var_idx, residual / pref_coeff)
            else:
                _set_var(var_idx, 0.0)

    # Any variable never constrained stays 0 (not written into the map below).
    residual_inf = float(np.max(np.abs(A @ x_sol - b)))

    cov_dep_formation_enthalpies_map = {}
    for (target, eff), var_idx in pair_to_idx.items():
        if not determined[var_idx]:
            continue
        eps_val = float(x_sol[var_idx])
        if abs(eps_val) < 1e-9:
            continue
        if ignore_small_cov_deps and abs(eps_val) < _COV_DEP_SMALL_J:
            continue
        cov_dep_formation_enthalpies_map.setdefault(target, {})[eff] = eps_val

    return cov_dep_formation_enthalpies_map, residual_inf


class SurfaceMechanism:
    def __init__(self, species_database: SpeciesDatabase, surface_site_density: float, mechanism_file_content: str | None = None):
        """
        :param species_database: SpeciesDatabase instance containing all species information
        :param surface_site_density: surface site density in mol/cm^2
        """
        self.reactions: List[SurfaceReactionEntry] = []
        self.surface_site_density = surface_site_density
        self.species_database = species_database
        self.metadata: SurfaceMechanismMetadata | None = None
        if mechanism_file_content is not None:
            self.init_from_mechanism_file_content(mechanism_file_content)

    def __str__(self) -> str:
        lines = [
            "---SurfaceMechanism---",
            f"ID: {self.metadata.id if self.metadata else None}",
            f"Surface name: {self.metadata.surface_name if self.metadata else None}",
            f"Surface site: {self.metadata.surface_site if self.metadata else None}",
            f"Site density: {self.surface_site_density:.3E} mol/cm^2",
            f"Species: {len(self.species_database.species)} total, {len(self.species_database.get_surface_species())} surface, {sum(1 for s in self.species_database.species.values() if s.phase == 'G')} gas",
            f"Reactions: {len(self.reactions)} (Stick: {sum(1 for r in self.reactions if r.reaction_type == 'Stick')}, Arrhenius: {sum(1 for r in self.reactions if r.reaction_type == 'Arrhenius')})",
            f"Author: {self.metadata.author if self.metadata else None}",
            f"DOI: {self.metadata.doi if self.metadata else None}",
        ]
        return "\n".join(lines)

    @staticmethod
    def list() -> tuple[str, ...]:
        """Return sorted ids of packaged surface mechanisms shipped with py-detchem."""
        from detchem.mechanisms._catalog import list_pack_ids

        return list_pack_ids()

    @staticmethod
    def load(name: str) -> "SurfaceMechanism":
        """Load a packaged surface mechanism by catalog id."""
        pack = load_pack(name)
        species_database = SpeciesDatabase(
            surface_site=pack.surface_site,
            thermdata_content=pack.thermdata_content,
            moldata_content=pack.moldata_content,
        )
        mechanism = SurfaceMechanism(
            species_database=species_database,
            surface_site_density=pack.surface_site_density,
            mechanism_file_content=pack.mechanism_content,
        )
        mechanism.metadata = SurfaceMechanismMetadata(
            id=pack.id,
            surface_name=pack.surface_name,
            surface_site=pack.surface_site,
            surface_site_density=pack.surface_site_density,
            author=pack.author,
            doi=pack.doi,
        )
        return mechanism

    def as_surface_dict(self) -> Dict[str, "SurfaceMechanism"]:
        """Return ``{surface_name: self}`` for driver ``surface=`` kwargs."""
        if self.metadata is None:
            raise ValueError(
                "as_surface_dict() requires catalog metadata; "
                "load the mechanism with SurfaceMechanism.load(...)."
            )
        return {self.metadata.surface_name: self}

    def get_reaction(self, stoichiometry: Dict[str,float]) -> SurfaceReactionEntry:
        for rxn in self.reactions:
            if rxn.stoichiometry == stoichiometry:
                return rxn
        raise ValueError(f"Reaction with stoichiometry {stoichiometry} not found in mechanism database.")

    def get_reaction_index(self, stoichiometry: Dict[str,float]) -> int:
        for i, rxn in enumerate(self.reactions):
            if rxn.stoichiometry == stoichiometry:
                return i
        raise ValueError(f"Reaction with stoichiometry {stoichiometry} not found in mechanism database.")

    def get_reaction_from_equation(self, equation: str) -> SurfaceReactionEntry:
        target_stoich = self._reaction_string_to_stoichiometry(equation)
        return self.get_reaction(target_stoich)

    def get_reaction_index_from_equation(self, equation: str) -> int:
        target_stoich = self._reaction_string_to_stoichiometry(equation)
        return self.get_reaction_index(target_stoich)

    def _reaction_string_to_stoichiometry(self, equation: str) -> Stoichiometry:
        """Parse a reaction equation into stoichiometry by splitting on ``+`` / ``>``.

        Accepts fixed-width DETCHEM equations and space-separated forms.
        Equilibrium equations using ``=`` are not supported.
        """
        equation = equation.strip()
        if "=" in equation:
            raise ValueError(
                f"Equilibrium equations with '=' are not supported: {equation!r}"
            )

        tokens = re.split(r"\s*([+>])\s*", equation) #  Splits into reaction signs ("+", ">") and species
        stoich: Stoichiometry = {}
        current_sign = -1  # Start with reactants
        saw_arrow = False

        for token in tokens:
            if token == "+":
                continue
            if token == ">":
                if saw_arrow:
                    raise ValueError(
                        f"Reaction equation has more than one '>': {equation!r}"
                    )
                current_sign = 1
                saw_arrow = True
                continue

            spec = token.strip()
            if not spec:
                continue
            if len(spec) > 8:
                raise ValueError(
                    f"Species name longer than 8 characters: {spec!r}"
                )
            stoich[spec] = stoich.get(spec, 0) + current_sign

        if not saw_arrow:
            raise ValueError(
                f"Reaction equation missing '>': {equation!r}"
            )
        return stoich

    def add_reaction(self, reaction: SurfaceReactionEntry):
        self.reactions.append(reaction)

    def init_from_mechanism_file_path(self, mechanism_file_path: str, allow_thermodynamic_inconsistencies: bool = False, ignore_small_cov_deps: bool = False):
        with open(mechanism_file_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.init_from_mechanism_file_content(
            mechanism_file_content=content,
            allow_thermodynamic_inconsistencies=allow_thermodynamic_inconsistencies,
            ignore_small_cov_deps=ignore_small_cov_deps
        )

    def init_from_mechanism_file_content(self, mechanism_file_content: str, allow_thermodynamic_inconsistencies: bool = False, ignore_small_cov_deps: bool = False):
        lines = mechanism_file_content.splitlines()
        parsed_cov_lines = [] # {reaction: SurfaceReactionEntry, cov_dep_activation_energies: {effector_species: eps_value}}

        i = 0
        while i < len(lines):
            raw_line = lines[i]
            trimmed = raw_line.strip()

            # Skip comments and headers
            if not trimmed or trimmed.startswith(('!', 'SURF', '****', '#')) or all(c == '*' for c in trimmed):
                if trimmed == 'END': break
                i += 1
                continue

            # Flag sticking reactions
            is_sticking = False
            if trimmed == 'STICK':
                is_sticking = True
                i += 1
                raw_line = lines[i]

            # Fixed-width: first 45 chars are species/seps (5 * 9)
            eq_part = raw_line[:45]
            kin_part = raw_line[45:].replace('*', ' ')
            kin_values = kin_part.split()

            if not kin_values:
                i += 1
                continue

            # Parse stoichiometry
            stoich = {}
            is_rev = False
            current_sign = -1  # Reactants initially

            for start in range(0, 45, 9):
                spec = eq_part[start:start+8].strip()
                sep = eq_part[start+8:start+9]

                if spec:
                    stoich[spec] = stoich.get(spec, 0) + current_sign

                if sep in ('>', '='):
                    current_sign = 1  # Products switch
                    if sep == '=': is_rev = True

            # Differentiate A and S0
            rxn_type = 'Stick' if is_sticking else 'Arrhenius'
            kin_data = {
                'beta': float(kin_values[1]),
                'Ea': float(kin_values[2])*1000  # Convert kJ/mol to J/mol
            }
            if is_sticking:
                kin_data['S0'] = float(kin_values[0])
            else:
                kin_data['A'] = float(kin_values[0])

            rxn = SurfaceReactionEntry(
                stoichiometry=stoich,
                reaction_type=rxn_type,
                kinetics=kin_data,
                parent=self
            )

            # Parse coverage dependency ($) lines
            i += 1
            cov_dep_activation_energies = {} # {effector_species: eps_value}
            while i < len(lines) and lines[i].strip().startswith('$'):
                parts = lines[i].strip()[1:].split()
                effector_spec = parts[0]
                mu_val = float(parts[1])
                eps_val = float(parts[2])

                # Add coverage dependent reaction order to the reaction entry
                rxn.add_coverage_dependency(species_name=effector_spec, mu=mu_val)
                # Add coverage dependent activation energy to the dictionary for later solving
                cov_dep_activation_energies[effector_spec] = eps_val*1e3 # Convert kJ/mol to J/mol
                i += 1
            # Add coverage dependent activation energy list for later solving
            parsed_cov_lines.append({
                'reaction': rxn,
                'cov_dep_activation_energies': cov_dep_activation_energies,
            })

            self.reactions.append(rxn)

            # Create the explicit reverse reaction if a '=' reaction was defined
            if is_rev:
                if rxn_type == 'Stick':
                    raise ValueError(f"Defining stick reactions as reversible ('=') is not allowed. Please define both forward and backward reactions explicitly ('>').")
                rev_rxn = SurfaceReactionEntry(
                    stoichiometry={elem: -nu for elem,nu in stoich.items()},
                    reaction_type=rxn_type,
                    kinetics=kin_data,
                    parent=self,

                )
                rev_rxn.recompute_arrhenius_via_regression()
                self.reactions.append(rev_rxn)



        cov_dep_Hf_map, residual_inf = _solve_cov_dep_activation_energies_to_formation_enthalpies(
            parsed_cov_lines, ignore_small_cov_deps
        )
        # residual_inf is ||Ax-b||_∞ in J/mol; tolerate half ULP of .3F kJ file format.
        if residual_inf > _COV_DEP_ROUNDING_TOL_J:
            residual_kj = residual_inf * 1e-3
            warning_message = (
                f"Warning: High Chebyshev residual ({residual_kj:.6g} kJ/mol) in coverage "
                f"dependent formation enthalpy solving. Mechanism is thermodynamically inconsistent."
            )
            if allow_thermodynamic_inconsistencies:
                logging.warning(warning_message)
            else:
                raise ValueError(warning_message)
        for target, effectors in cov_dep_Hf_map.items():
            target_spec = self.species_database.get_species(target)
            target_spec.coverage_dep_hf = effectors

    def write_mechanism_legacy(self) -> str:
        output = ["SURFACE MECHANISM"]  # Documentation: First line must begin with SURF

        for rxn in self.reactions:
            # 1. Handle STICK prefix line
            if rxn.reaction_type == 'Stick':
                output.append("STICK")

            eq_str = rxn.get_equation()

            # 3. Format Kinetic Data (E10.3, F7.1, F10.1) in documentation but .3 for better precision
            # Fetch A or S0 based on reaction type
            a_val = rxn.kinetics.get('A') if rxn.reaction_type == 'Arrhenius' else rxn.kinetics.get('S0')
            beta = rxn.kinetics.get('beta', 0.0)
            ea = rxn.kinetics.get('Ea', 0.0) * 1e-3

            kin_str = f"{a_val:>10.3E}{beta:>7.3F}{ea:>10.3F}"
            output.append(f"{eq_str}{kin_str}")

            coverage_deps: Dict[str, Dict[str, float]] = {} # {species_name: {'mu': float, 'epsilon': float}}
            # Iterate over all the reactants to find species with coverage dependant formation enthalpies
            for spec, coeff in rxn.stoichiometry.items():
                if coeff < 0:
                    sp = self.species_database.get_species(spec)
                    if hasattr(sp, 'coverage_dep_hf') and sp.coverage_dep_hf:
                        for dep_spec, epsilon in sp.coverage_dep_hf.items():
                            if dep_spec not in coverage_deps:
                                coverage_deps[dep_spec] = {
                                    'mu': 0.0,
                                    'epsilon': 0.0
                                }

                            mu: float = rxn.coverage_dep_rxn_orders.get(dep_spec, 0.0)
                            coverage_deps[dep_spec]['mu'] += mu
                            # Scale cov. dependant formation enthalpy by the stoichiometric coefficient of the reactant species
                            # Negative sign, because reactants have negative stoichiometric coefficients
                            coverage_deps[dep_spec]['epsilon'] += - epsilon * coeff
            # Iterate over all the coverage dependent reaction orders and add them to the coverage_deps dictionary if they are not already present
            for dep_spec, mu in rxn.coverage_dep_rxn_orders.items():
                if dep_spec not in coverage_deps:
                    coverage_deps[dep_spec] = {
                        'mu': mu,
                        'epsilon': 0.0
                    }
                else:
                    coverage_deps[dep_spec]['mu'] = mu

            # 4. Format Coverage Lines ($)
            # $ + Species (8) + Padding (46) + mu (7) + epsilon (10)
            # epsilon stored in J/mol internally; DETCHEM file uses kJ/mol (same as Ea).
            for dep_spec, dep in coverage_deps.items():
                prefix = f"${dep_spec:<8}"
                padding = " " * 46
                mu_val = f"{dep['mu']:>7.3F}"
                eps_val = f"{dep['epsilon'] * 1e-3:>10.3F}"
                output.append(f"{prefix}{padding}{mu_val}{eps_val}")

        output.append("END")
        return "\n".join(output)

    def write_mechanism_new(self) -> str:
        """Serialize free-form reactions as DETCHEM input text."""
        # Use typing.List: classmethod ``list`` shadows the builtin in this class body.
        detchem_nodes: List[DetchemNode] = []

        for rxn in self.reactions:
            node: DetchemNode = {}
            # Append later for less type warnings
            value: List[DetchemNode] = []

            # 1. Handle STICK prefix line
            if rxn.reaction_type == 'Stick':
                node['name'] = "STICK"
            else:
                node['name'] = "REACTION"

            value.append({"value": rxn.get_equation_freeform()})

            # Fetch A or S0 based on reaction type
            if rxn.reaction_type == 'Arrhenius':
                value.append({"name": "A/cm_units", "value": rxn.kinetics.get('A')})
            else:
                value.append({"name": "S0", "value": rxn.kinetics.get('S0')})
            value.append({"name": "beta", "value":rxn.kinetics.get('beta', 0.0)})
            value.append({"name": "Ea/J_mol", "value":rxn.kinetics.get('Ea',0.0)})

            coverage_deps: Dict[str, Dict[str, float]] = {} # {species_name: {'mu': float, 'epsilon': float}}
            # Iterate over all the reactants to find species with coverage dependant formation enthalpies
            for spec, coeff in rxn.stoichiometry.items():
                if coeff < 0:
                    sp = self.species_database.get_species(spec)
                    if hasattr(sp, 'coverage_dep_hf') and sp.coverage_dep_hf:
                        for dep_spec, epsilon in sp.coverage_dep_hf.items():
                            if dep_spec not in coverage_deps:
                                coverage_deps[dep_spec] = {
                                    'mu': 0.0,
                                    'epsilon': 0.0
                                }

                            mu: float = rxn.coverage_dep_rxn_orders.get(dep_spec, 0.0)
                            coverage_deps[dep_spec]['mu'] += mu
                            # Scale cov. dependant formation enthalpy by the stoichiometric coefficient of the reactant species
                            # Negative sign, because reactants have negative stoichiometric coefficients
                            coverage_deps[dep_spec]['epsilon'] += - epsilon * coeff
            # Iterate over all the coverage dependent reaction orders and add them to the coverage_deps dictionary if they are not already present
            for dep_spec, mu in rxn.coverage_dep_rxn_orders.items():
                if dep_spec not in coverage_deps:
                    coverage_deps[dep_spec] = {
                        'mu': mu,
                        'epsilon': 0.0
                    }
                else:
                    coverage_deps[dep_spec]['mu'] = mu

            for spec, dep in coverage_deps.items():
                mu_val = dep.get('mu', 0.0)
                eps_val = dep.get('epsilon', 0.0)
                if mu_val == 0.0 and eps_val == 0.0:
                    continue
                cov_parts = [spec]
                if mu_val != 0.0:
                    cov_parts.append(f"mu={mu_val}")
                if eps_val != 0.0:
                    cov_parts.append(f"epsilon={eps_val} [J/mol]")
                value.append({
                    "name": "COV",
                    "value": [{"value": " ".join(cov_parts)}],
                })

            node["value"] = value
            detchem_nodes.append(node)

        return stringify_detchem_node(detchem_nodes)

    # def rate_constants(self, T_std: float) -> List[float]:
    #     """Returns a list of rate constants for all reactions at standard conditions."""
    #     k = []
    #     for rxn in self.reactions:
    #         k.append(rxn.rate_constant(T_std))
    #     return k

    def separate_fwd_and_rev_reactions(self) -> Tuple[List[SurfaceReactionEntry], List[SurfaceReactionEntry]]:
        fwd_reactions: List[SurfaceReactionEntry] = []
        fwd_equations: List[str] = []

        rev_reactions: List[SurfaceReactionEntry] = []
        rev_equations: List[str] = []

        for reaction in self.reactions:
            rev_reaction = self.get_reverse_reaction(reaction)
            equation = reaction.get_equation()
            rev_equation = rev_reaction.get_equation()

            if rev_equation in fwd_equations:
                # Check if the reverse reaction of the current reaction is already in the forward reactions list
                rev_reactions.append(reaction)
                rev_equations.append(equation)
            else:
                # If the reverse reaction is not in the forward reactions list, add the current reaction to the forward reactions list
                fwd_reactions.append(reaction)
                fwd_equations.append(equation)

        return fwd_reactions, rev_reactions

    def get_reverse_reaction(self, reaction: SurfaceReactionEntry) -> SurfaceReactionEntry:
        """
        Returns the reverse reaction entry corresponding to the given reaction.
        The reverse reaction has the same stoichiometry but with all coefficients negated.
        """
        reverse_stoich = {s: -c for s, c in reaction.stoichiometry.items()}
        for rxn in self.reactions:
            if rxn.stoichiometry == reverse_stoich:
                return rxn
        raise ValueError("Reverse reaction not found in the mechanism.")

    def is_mechanism_thermodynamically_consistent(self, T_min = 300, T_max = 1000, abs_tol: float = 1e-8, rel_tol:float = 1e-3) -> bool:
        for rxn in self.reactions:
            current_kinetics = rxn.get_arrhenius_kinetics()
            recomputed_kinetics = rxn.recompute_arrhenius_via_regression(T_min=T_min, T_max=T_max,update_self=False)

            for param in ['A', 'beta', 'Ea']:
                if not math.isclose(current_kinetics[param], recomputed_kinetics[param], abs_tol=abs_tol, rel_tol=rel_tol):
                    print(f"Thermodynamic inconsistency detected in reaction {rxn.get_equation()}:")
                    print(f"  Current {param}: {current_kinetics[param]:.3E}, Recomputed {param}: {recomputed_kinetics[param]:.3E}")
                    return False
        return True

    def check_validity(
        self,
        T_min: float = 300,
        T_max: float = 1000,
        T_ref: float | None = None,
        abs_tol: float = 1e-8,
        rel_tol: float = 1e-3,
    ) -> bool:
        """
        Run mechanism and thermo sanity checks; print one summary; never raise for failed checks.

        Returns True only if every check passes.
        """
        return check_surface_mechanism_validity(
            self,
            T_min=T_min,
            T_max=T_max,
            T_ref=T_ref,
            abs_tol=abs_tol,
            rel_tol=rel_tol,
        )
