import math
import numpy as np
from scipy.optimize import brentq
from math import pi
from typing import List, Dict, TypedDict, Literal
from detchem.SpeciesDatabase.ATOMIC_WEIGHTS import ATOMIC_WEIGHTS
from detchem.custom_types import Stoichiometry, UnityFraction, NumericalUnityFraction, TransportData
from detchem.DETCHEM_GLOBALS import Constants
from detchem.utils.validate_and_parse_unity_fraction import validate_and_parse_unity_fraction

"""

TODO
- Allow gas-phase mechanisms
- Require phase definitions for thermdata species. One read ignore case, but internally store upper case
- Allow multi-surface mechanisms
- Marry thermodynamic consistency for kinetic parameters and coverage deps (is_mechanism_thermodynamically_consistent)
- Implement adjust
"""


"""
Small helpers
"""

class SpeciesDatabaseEntry():
    def __init__(self, name:str, elements: Dict[str, int], phase: str, t_low: float, t_high: float, t_jump: float, nasa_high: List[float], nasa_low: List[float], sigma: int = 0):
        self.name = name
        self.elements = elements
        self.phase = phase # "S" or "G"
        self.t_low = t_low
        self.t_high = t_high
        self.t_jump = t_jump
        self.nasa_high = np.array(nasa_high).reshape(7, 1) # a1...a7 for T_jump < T < T_high
        self.nasa_low = np.array(nasa_low).reshape(7, 1) # a1...a7 for T_low < T < T_jump
        self.sigma = sigma
        self.coverage_dep_hf: Dict[str, float] = {}  # {effector_species: epsilon_J_per_mol}
        """
        Stores coverage-dependent enthalpy adjustments for this species.
        """
        self.transportData: TransportData | None = None  # Optional transport data for the species
        # Caches for performance
        self._cache = {}

    def __str__(self) -> str:
        lines = [
            "---SpeciesDatabaseEntry---",
            f"Name: {self.name}",
            f"Phase: {self.phase}",
            f"Elements: {self.elements}",
            f"T range: {self.t_low} / {self.t_jump} / {self.t_high} K",
            f"Thermo at {Constants.T_std} K:",
            f"\tHf = {self.get_hf(Constants.T_std) * 1e-3:.3f}e3 J/mol",
            f"\tS = {self.get_s(Constants.T_std):.3f} J/(mol·K)",
            f"\tCp = {self.get_cp(Constants.T_std):.3f} J/(mol·K)",
            f"Sigma: {self.sigma}",
            f"Coverage-dep Hf: {self.coverage_dep_hf if self.coverage_dep_hf else None}",
            (
                f"Transport: geom={self.transportData['geometry_index']}, "
                f"eps/k={self.transportData['lennard_jones_potential_well_depth']:.3f}, "
                f"sigma={self.transportData['lennard_jones_collision_diameter']:.3f}, "
                f"mu={self.transportData['dipole_moment']:.3f}, "
                f"alpha={self.transportData['polarizability']:.3f}, "
                f"Z_rot={self.transportData['rotational_relaxation_collision_number']:.3f}"
            ) if self.transportData else "Transport: None",
        ]
        return "\n".join(lines)

    def _get_coeffs(self, T: float) -> List[float]:
        """Selects the correct NASA coefficients based on T_jump."""
        if T >= self.t_jump:
            return self.nasa_high
        return self.nasa_low

    def _get_coeffs_vec(self, T_arr):
        """Zero-loop coefficient selection using broadcasting."""
        # T_arr is (N,) -> Reshaped or handled by np.where broadcasting
        # np.where returns a (7, N) array by picking from (7, 1) sources
        return np.where(T_arr >= self.t_jump, self.nasa_high, self.nasa_low)

    def get_gf(self, T: float | np.ndarray) -> float | np.ndarray:
        # 1. Scalar Cache Lookup
        if np.isscalar(T):
            cache_key = ("gf", float(T))
            if cache_key in self._cache:
                return self._cache[cache_key]

        # 2. Vectorized Computation
        res = self.get_hf(T) - T * self.get_s(T)  # G = H - T*S

        # 3. Cache and Return
        if np.isscalar(T):
            self._cache[cache_key] = res
            return res
        return res

    def get_hf(self, T: float | np.ndarray) -> float | np.ndarray:
        # 1. Scalar Cache Lookup
        if np.isscalar(T):
            cache_key = ("hf", float(T))
            if cache_key in self._cache: return self._cache[cache_key]

        # 2. Vectorized Computation
        T_arr = np.atleast_1d(T)
        a = self._get_coeffs_vec(T_arr)
        # Horner's Method: H/R = a6 + T*(a1 + T*(a2/2 + T*(a3/3 + T*(a4/4 + T*a5/5))))
        res = Constants.R * (a[5] + T_arr * (a[0] + T_arr * (a[1]/2 + T_arr * (a[2]/3 + T_arr * (a[3]/4 + T_arr * a[4]/5)))))

        # 3. Cache and Return
        if np.isscalar(T):
            self._cache[cache_key] = res[0]
            return res[0]
        return res

    def get_s(self, T: float | np.ndarray) -> float | np.ndarray:
        if np.isscalar(T):
            cache_key = ("s", float(T))
            if cache_key in self._cache: return self._cache[cache_key]

        T_arr = np.atleast_1d(T)
        a = self._get_coeffs_vec(T_arr)
        # Horner's Method: S/R = a7 + a1*lnT + T*(a2 + T*(a3/2 + T*(a4/3 + T*a5/4)))
        res = Constants.R * (a[6] + a[0] * np.log(T_arr) + T_arr * (a[1] + T_arr * (a[2]/2 + T_arr * (a[3]/3 + T_arr * a[4]/4))))

        if np.isscalar(T):
            self._cache[cache_key] = res[0]
            return res[0]
        return res

    def get_cp(self, T: float | np.ndarray) -> float | np.ndarray:
        if np.isscalar(T):
            cache_key = ("cp", float(T))
            if cache_key in self._cache: return self._cache[cache_key]

        T_arr = np.atleast_1d(T)
        a = self._get_coeffs_vec(T_arr)
        # Horner's Method: Cp/R = a1 + T*(a2 + T*(a3 + T*(a4 + T*a5)))
        res = Constants.R * (a[0] + T_arr * (a[1] + T_arr * (a[2] + T_arr * (a[3] + T_arr * a[4]))))

        if np.isscalar(T):
            self._cache[cache_key] = res[0]
            return res[0]
        return res

    def update_hf(self, hf_target: float, T: float = None):
        """
        Adjusts a6 coefficients to set Hf at a specific temperature.
        hf_target: Desired enthalpy in J/mol.
        """
        if T is None:
            T = Constants.T_std  # Default to standard temperature if not provided

        # Calculate the current enthalpy at the reference temperature
        hf_current = self.get_hf(T)

        # Calculate the required shift in the a6 coefficient
        # Since H = R * (... + a6), delta_a6 = (H_target - H_current) / R
        delta_a6 = (hf_target - hf_current) / Constants.R

        # Apply the shift to both temperature ranges to maintain continuity
        self.nasa_low[5] += delta_a6
        self.nasa_high[5] += delta_a6
        self.invalidate_cache()
        return self.get_hf(T)

    def update_s(self, s_target: float, T: float = None):
        """
        Adjusts a7 coefficients to set Entropy at a specific temperature.
        s_target: Desired entropy in J/(mol·K).
        """
        if T is None:
            T = Constants.T_std

        # Calculate current entropy at T
        s_current = self.get_s(T)

        # Calculate shift for a7
        # Since S = R * (... + a7), delta_a7 = (S_target - S_current) / R
        delta_a7 = (s_target - s_current) / Constants.R

        # Shift both ranges to maintain continuity at T_jump
        self.nasa_low[6] += delta_a7
        self.nasa_high[6] += delta_a7
        self.invalidate_cache()
        return self.get_s(T)

    def c_i_std(self, surface_site_density: float = None, T = Constants.T_std) -> float:
        if self.phase == 'G':
            p_std = 101325.0  # Standard pressure in Pa
            c_i_std_m3 =  p_std / (Constants.R * T) # in mol/m^3
            # convert to mol/cm^3
            c_i_std_cm3 = c_i_std_m3 / 1e6
            return c_i_std_cm3
        elif self.phase == 'S':
            if surface_site_density is None:
                raise ValueError("Surface site density must be provided for solid species.")
            return surface_site_density / self.sigma # TODO: Is this correct? Should it be divided by sigma?
        else:
            raise ValueError(f"Unknown phase '{self.phase}' for species.")

    def concentration_mol_cm3(self, mole_fraction: float, T: float, p: float) -> float:
        """Ideal-gas concentration at actual pressure p (Pa), in mol/cm^3. Gas species only."""
        if self.phase != 'G':
            raise ValueError("concentration_mol_cm3 is only defined for gas-phase species.")
        return mole_fraction * (p / (Constants.R * T)) * 1e-6

    def invalidate_cache(self):
        self._cache = {}

class SpeciesDatabase():
    # Chemkin/DETCHEM default temperature range when none is present in the file
    DEFAULT_T_LOW = 300.0
    DEFAULT_T_COMMON = 1000.0
    DEFAULT_T_HIGH = 5000.0

    def __init__(self, surface_site: str, thermdata_content: str | None = None, moldata_content: str | None = None):
        self.species: Dict[str, SpeciesDatabaseEntry] = {}
        self.surface_site = surface_site
        self.default_temperatures: tuple = (
            self.DEFAULT_T_LOW,
            self.DEFAULT_T_COMMON,
            self.DEFAULT_T_HIGH,
        )
        if thermdata_content:
            self.init_from_thermdata(thermdata_content)
        if moldata_content:
            self.init_from_moldata(moldata_content)

    def __str__(self) -> str:
        lines = [
            "---SpeciesDatabase---",
            f"Surface site: {self.surface_site}",
            f"Default T: {self.default_temperatures[0]} / {self.default_temperatures[1]} / {self.default_temperatures[2]} K",
            f"Species: {len(self.species)} total, {len(self.get_surface_species())} surface, {sum(1 for s in self.species.values() if s.phase == 'G')} gas",
            f"Transport data: {sum(1 for s in self.species.values() if s.transportData is not None)} species",
        ]
        return "\n".join(lines)

    def init_from_thermdata(self, thermdata_content: str):
        lines = thermdata_content.splitlines()
        # Filter out comments and empty lines
        lines = [l for l in lines if l.strip() and not l.startswith(('!', '#'))]
        if lines[0] == 'THERMO':
            lines = lines[1:]
        if lines:
            parts = lines[0].strip().split()
            if len(parts) == 3:
                try:
                    # Attempt to parse all three as floats
                    temps = [float(p) for p in parts]
                    # If successful, this is the default temperatures line. Store and skip it.
                    self.default_temperatures = (temps[0], temps[1], temps[2])
                    lines = lines[1:]
                except ValueError:
                    # Not a temperature line (e.g., it's a species name or comment)
                    pass
        if lines[-1] == 'END':
            lines = lines[:-1]

        raw_data_map = {}

        # --- Pass 1: Parse all raw data into a temporary dictionary ---
        for i in range(0, len(lines), 4):
            try:
                l1, l2, l3, l4 = lines[i:i+4]
                name = l1[0:8].strip()

                # Parse Atoms
                elements = {}
                for start in range(24, 44, 5):
                    chunk = l1[start:start+5]
                    symbol = "".join(filter(str.isalpha, chunk)).strip()
                    count_str = "".join(filter(str.isdigit, chunk)).strip()
                    if symbol:
                        elements[symbol] = int(count_str) if count_str else 1

                # Parse Temperatures
                try:
                    t_low = float(l1[47:57].strip())
                    t_high = float(l1[57:67].strip())
                    t_jump_str = l1[67:75].strip()
                    t_jump = float(t_jump_str) if t_jump_str else 1000.0
                except ValueError:
                    # Fallback: if columns are shifted, isolate the temperature block and split by spaces
                    temp_tokens = l1[45:75].split()
                    t_low = float(temp_tokens[0])
                    t_high = float(temp_tokens[1])
                    t_jump = float(temp_tokens[2]) if len(temp_tokens) > 2 else 1000.0

                # Parse NASA Coefficients
                all_coeffs = []
                for coeff_line in [l2, l3, l4]:
                    for start in range(0, 75, 15):
                        val = coeff_line[start:start+15].strip()
                        if val:
                            val_clean = val.replace(" ", "")
                            all_coeffs.append(float(val_clean))

                if len(all_coeffs) < 14:
                    continue

                raw_data_map[name] = {
                    'elements': elements,
                    't_low': t_low,
                    't_high': t_high,
                    't_jump': t_jump,
                    'nasa_high': all_coeffs[0:7],
                    'nasa_low': all_coeffs[7:14],
                    'phase_hint': 'S' if ('(PD)' in name or '(s)' in name) else 'G'
                }
            except Exception as e:
                raise ValueError(f"Error parsing lines {i}-{i+3}: {e}\nLines:\n{lines[i:i+4]}")

        # --- Pass 2: Determine Surface Site Element and Instantiate ---
        surface_site_element = None
        if self.surface_site and self.surface_site in raw_data_map:
            # Get the first element of the designated surface site species (e.g., 'Pt' or 'Pd')
            surface_site_elements = raw_data_map[self.surface_site]['elements'].keys()
            if surface_site_elements:
                surface_site_element = next(iter(surface_site_elements))
            pass

        for name, data in raw_data_map.items():
            sigma = 0
            phase = data['phase_hint']

            if surface_site_element and surface_site_element in data['elements']:
                # Occupancy is the count of the surface element in this species
                sigma = data['elements'][surface_site_element]
                # If it contains the surface element, it is inherently a surface species
                phase = 'S'

            if phase == 'S':
                pass

            if name in self.species:
                raise ValueError(f"Duplicate species name '{name}' found in thermdata.")

            self.species[name] = SpeciesDatabaseEntry(
                name=name,
                elements=data['elements'],
                phase=phase,
                t_low=data['t_low'],
                t_high=data['t_high'],
                t_jump=data['t_jump'],
                nasa_high=data['nasa_high'],
                nasa_low=data['nasa_low'],
                sigma=sigma
            )
        if self.surface_site not in self.species:
            species_with_0_nasa = (spec_name for spec_name, entry in self.species.items() if all(entry.nasa_high ==0) and all(entry.nasa_low) ==0)
            raise ValueError(f"Surface site species '{self.surface_site}' not found in thermdata. Did you mean one of these: {', '.join(species_with_0_nasa)}")

    def init_from_moldata(self, moldata_content: str):
        lines = moldata_content.splitlines()
        # Filter out comments and empty lines
        lines = [l for l in lines if l.strip() and not l.startswith(('!', '#', '-', '*'))]
        if lines[-1] == 'END':
            lines = lines[:-1]

        parsed_data: Dict[str, TransportData] = {}

        for line in lines:
            parts = line.split()
            if len(parts) < 7:
                raise ValueError(f"Invalid moldata line: '{line}'. Expected at least 6 numeric fields after the name.")

            spec_name = parts[0]
            numeric_values: List[float] = []
            comment_start = len(parts)
            for i in range(1, len(parts)):
                try:
                    numeric_values.append(float(parts[i]))
                except ValueError:
                    comment_start = i
                    break

            # DETCHEM: geom, MW, eps/k, sigma, dipole, polarizability, Z_rot
            # CHEMKIN: geom, eps/k, sigma, dipole, polarizability, Z_rot
            if len(numeric_values) >= 7:
                geom, _mw, eps, sigma, dipole, polar, z_rot = numeric_values[:7]
            elif len(numeric_values) >= 6:
                geom, eps, sigma, dipole, polar, z_rot = numeric_values[:6]
            else:
                raise ValueError(
                    f"Invalid moldata line: '{line}'. Expected 6 (CHEMKIN) or 7 (DETCHEM) numeric fields after the name, got {len(numeric_values)}."
                )

            transport_data: TransportData = {
                "geometry_index": int(geom),  # type: ignore
                "lennard_jones_potential_well_depth": eps,
                "lennard_jones_collision_diameter": sigma,
                "dipole_moment": dipole,
                "polarizability": polar,
                "rotational_relaxation_collision_number": z_rot,
                "comment": " ".join(parts[comment_start:]) if comment_start < len(parts) else None,
            }

            parsed_data[spec_name] = transport_data

        # Apply the transport data to the species database entries
        for spec_name, transport_data in parsed_data.items():
            if spec_name in self.species:
                self.get_species(spec_name).transportData = transport_data
            else:
                continue

    def write_moldata(self) -> str:
        """
        Generates a string formatted for a DETCHEM moldata file
        based on gas-phase species currently in the database.
        """
        output = []

        for name, entry in self.species.items():
            if entry.phase != "G":
                continue

            if entry.transportData is None:
                raise ValueError(
                    f"Species '{name}' missing transportData. "
                    "Either call 'init_from_moldata()' or add transport parameters."
                )

            td = entry.transportData
            geom = td["geometry_index"]
            eps = td["lennard_jones_potential_well_depth"]
            sigma = td["lennard_jones_collision_diameter"]
            dipole = td["dipole_moment"]
            polar = td["polarizability"]
            z_rot = td["rotational_relaxation_collision_number"]
            comment = td.get("comment")

            # Standard DETCHEM moldata format (species name + 6 kinetic theory fields)
            line = f"{name:<9} {geom:1d} {eps:9.3f} {sigma:7.3f} {dipole:7.3f} {polar:7.3f} {z_rot:8.3f}"

            if comment:
                line = f"{line} {comment.strip()}"

            # Truncate at column 80 per specification
            line = line[:80].rstrip()
            output.append(line)

        output.append("END")
        return "\n".join(output)




    def species_names(self) -> List[str]:
        return [entry.name for entry in self.species.values()]

    def get_species(self, name: str) -> SpeciesDatabaseEntry:
        spec = self.species.get(name)
        if spec is None:
            raise ValueError(f"Species '{name}' not found in database.")
        else:
            return spec

    def get_species_index(self, name: str) -> int:
        for i, key in enumerate(self.species.keys()):
            if key == name:
                return i
        raise ValueError(f"Species '{name}' not found in database.")

    def get_surface_species(self) -> List[SpeciesDatabaseEntry]:
        return [entry for name, entry in self.species.items() if entry.phase == 'S']

    def get_surface_species_indexes(self) -> List[int]:
        return [i for i, (name, entry) in enumerate(self.species.items()) if entry.phase == 'S']

    def get_reaction_enthalpy(self, stoichiometry: Stoichiometry, T: float) -> float:
        """Calculates Delta H_rxn = Sum(nu_i * H_i)"""
        total_h = 0.0
        for name, coeff in stoichiometry.items():
            sp = self.get_species(name)
            total_h += coeff * sp.get_hf(T)
        return total_h

    def get_reaction_entropy(self, stoichiometry: Stoichiometry, T: float) -> float:
        """Calculates Delta S_rxn = Sum(nu_i * S_i)"""
        total_s = 0.0
        for name, coeff in stoichiometry.items():
            sp = self.get_species(name)
            total_s += coeff * sp.get_s(T)
        return total_s

    def get_reaction_gibbs(self, stoichiometry: Stoichiometry, T: float) -> float:
        """Calculates Delta G_rxn = Delta H_rxn - T * Delta S_rxn"""
        delta_h = self.get_reaction_enthalpy(stoichiometry, T)
        delta_s = self.get_reaction_entropy(stoichiometry, T)
        return delta_h - T * delta_s

    def get_reaction_cp(self, stoichiometry: Stoichiometry, T: float) -> float:
        """Calculates Delta Cp_rxn = Sum(nu_i * Cp_i)"""
        total_cp = 0.0
        for name, coeff in stoichiometry.items():
            sp = self.get_species(name)
            if sp:
                total_cp += coeff * sp.get_cp(T)
        return total_cp

    def get_molecular_weight(self, name: str) -> float:
        """Calculates molecular weight based on elemental composition in g/mol."""
        sp = self.get_species(name)
        if sp is None:
            raise ValueError(f"Species '{name}' not found in database.")
        mw = 0.0
        for elem, count in sp.elements.items():
            atomic_weight = ATOMIC_WEIGHTS.get(elem)
            if atomic_weight is None:
                raise ValueError(f"Atomic weight for element '{elem}' not found.")
            mw += atomic_weight * count
        return mw

    def mole_to_mass_fractions(self, mole_fractions: UnityFraction) -> NumericalUnityFraction:
        mole_fractions: NumericalUnityFraction = validate_and_parse_unity_fraction(mole_fractions)
        masses = {}
        for spec, x in mole_fractions.items():
            masses[spec] = x * self.get_molecular_weight(spec)
        total_mass = sum(masses.values())

        if total_mass == 0:
            return {spec: 0.0 for spec in mole_fractions}

        return {spec: mass / total_mass for spec, mass in masses.items()}

    def mass_to_mole_fractions(self, mass_fractions: UnityFraction) -> NumericalUnityFraction:
        mass_fractions: NumericalUnityFraction = validate_and_parse_unity_fraction(mass_fractions)
        moles = {}
        for spec, y in mass_fractions.items():
            moles[spec] = y / self.get_molecular_weight(spec)
        total_moles = sum(moles.values())

        if total_moles == 0:
            return {spec: 0.0 for spec in mass_fractions}

        return {spec: mol / total_moles for spec, mol in moles.items()}

    def equilibrium_mole_fractions(self, gas_species: List[str], mole_fractions: 'UnityFraction', T: float, p: float,
                                   threshold: float | int = 1e-20, p0=Constants.atm,
                                   max_iterations=200) -> NumericalUnityFraction:
        mole_fractions: NumericalUnityFraction = validate_and_parse_unity_fraction(mole_fractions)

        # Extract initial species and moles
        gas_species = [
            name for name in gas_species if self.get_species(name).phase == 'G'
        ]
        # Sort gas species by mole fraction in descending order
        gas_species.sort(key=lambda name: mole_fractions.get(name, 0.0), reverse=True)


        moles = np.array([mole_fractions.get(name, 0.0) for name in gas_species], dtype=float)
        N_s = len(gas_species)
        if N_s == 0:
            raise ValueError("No valid gas species provided for equilibrium calculation.")

        # Get all elements present in the system
        elements = set()
        for name in gas_species:
            elements.update(self.get_species(name).elements.keys())

        elements = list(elements)
        N_e = len(elements)

        nu_cut = 1e-12 # Most stoichiometric coefficient will be something like -1, 0.5, 2,... AND 0. The nu_cut is used to filter out very small coefficients that are effectively zero.
        ln_eq_tol = 1e-12 #
        n_log_floor = 1e-300
        ln_p_p0 = math.log(p / p0)

        for iteration in range(max_iterations):
            moles_old = np.copy(moles)
            n_tot = float(np.sum(moles))
            xi_pad = max(float(threshold) * 0.1, 1e-30) * max(n_tot, 1.0)

            # --- 1. Construct hypothetical reactions preferring those involving species with large amounts ---
            # Sort species by current mole amounts in descending order
            sorted_indices = np.argsort(-moles)
            sorted_species = [gas_species[i] for i in sorted_indices]

            # Build element matrix A (N_e x N_s) for the sorted species
            A = np.zeros((N_e, N_s), dtype=float)
            for i, elem in enumerate(elements):
                for j, spec_name in enumerate(sorted_species):
                    A[i, j] = self.get_species(spec_name).elements.get(elem, 0)

            # Find independent columns (species) to form the basis B
            # This ensures that "large amounts" species are chosen as the basis to balance the "small amounts" species
            rank_A = int(np.linalg.matrix_rank(A))
            independent_cols = []
            for j in range(N_s):
                test_cols = independent_cols + [j]
                if np.linalg.matrix_rank(A[:, test_cols]) > len(independent_cols):
                    independent_cols.append(j)
                if len(independent_cols) == min(N_e, rank_A):
                    break

            dependent_cols = [j for j in range(N_s) if j not in independent_cols]
            r = len(independent_cols)
            N_r = N_s - r  # Number of independent hypothetical reactions

            # Form reactions only if we have dependent species
            if N_r > 0 and r > 0:
                # Find independent rows for the basis
                independent_rows = []
                A_indep = A[:, independent_cols]
                for i in range(N_e):
                    test_rows = independent_rows + [i]
                    if np.linalg.matrix_rank(A_indep[test_rows, :]) > len(independent_rows):
                        independent_rows.append(i)
                    if len(independent_rows) == r:
                        break

                # Extract square basis matrix B and the remainder N_mat
                B = A[np.ix_(independent_rows, independent_cols)]
                N_mat = A[np.ix_(independent_rows, dependent_cols)]

                # Calculate stoichiometric coefficients for basis species: B * nu_B + N_mat * I = 0
                nu_B = -np.linalg.solve(B, N_mat)

                # Assemble the full stoichiometric matrix (N_s x N_r) aligned with ORIGINAL gas_species indexing
                nu_matrix = np.zeros((N_s, N_r))
                for k, dep_idx in enumerate(dependent_cols):
                    orig_dep_idx = sorted_indices[dep_idx]
                    nu_matrix[orig_dep_idx, k] = 1.0  # Set coefficient of the dependent species to 1

                    for i, indep_idx in enumerate(independent_cols):
                        orig_indep_idx = sorted_indices[indep_idx]
                        nu_matrix[orig_indep_idx, k] = nu_B[i, k]

                # --- 2. Equilibrate all reactions sequentially ---
                for k in range(N_r):
                    nu_k = nu_matrix[:, k]
                    active = np.abs(nu_k) > nu_cut
                    reaction_dict = {gas_species[j]: nu_k[j] for j in range(N_s) if active[j]}
                    delta_G0 = self.get_reaction_gibbs(reaction_dict, T)
                    ln_Kp = -delta_G0 / (Constants.R * T)

                    pos_nu = nu_k > nu_cut
                    neg_nu = nu_k < -nu_cut
                    xi_min = np.max(-moles[pos_nu] / nu_k[pos_nu]) if np.any(pos_nu) else -n_tot
                    xi_max = np.min(-moles[neg_nu] / nu_k[neg_nu]) if np.any(neg_nu) else n_tot
                    xi_min_safe = xi_min + xi_pad
                    xi_max_safe = xi_max - xi_pad
                    if xi_min_safe >= xi_max_safe:
                        continue

                    def objective_function(xi):
                        n_curr = moles + nu_k * xi
                        n_sum = np.sum(n_curr)
                        n_i = np.maximum(n_curr[active], n_log_floor)
                        ln_Q = np.sum(nu_k[active] * (np.log(n_i / n_sum) + ln_p_p0))
                        return ln_Q - ln_Kp

                    f_0 = objective_function(0.0)
                    if abs(f_0) < ln_eq_tol:
                        continue

                    f_min = objective_function(xi_min_safe)
                    f_max = objective_function(xi_max_safe)
                    if not np.isfinite(f_min) or not np.isfinite(f_max):
                        continue
                    if f_min * f_max > 0:
                        eta_k = xi_min_safe if abs(f_min) < abs(f_max) else xi_max_safe
                    else:
                        try:
                            eta_k = brentq(
                                objective_function,
                                xi_min_safe,
                                xi_max_safe,
                                xtol=max(float(threshold) * 0.1, 1e-22),
                                rtol=1e-14,
                                maxiter=200,
                            )
                        except ValueError:
                            continue

                    moles = np.maximum(moles + nu_k * eta_k, 0.0)
                    n_tot = float(np.sum(moles))

            # --- 3. Convergence Check ---
            max_diff = np.max(np.abs(moles - moles_old))
            if max_diff < threshold:
                break

        # Normalize to final mole fractions
        total_moles = np.sum(moles)
        if total_moles <= 0:
            return {name: 0.0 for name in gas_species}
        return {gas_species[i]: (moles[i] / total_moles) for i in range(N_s)}

    def write_thermdata(self) -> str:
        """
        Generates a string formatted for a DETCHEM thermdata file
        based on the species currently in the database.
        """
        output = []

        for name, entry in self.species.items():
            # --- Line 1: Header (Fixed Width) ---
            # (A8) Species Name
            line1 = f"{name:<8}"

            # (A16) Comments/Placeholder
            line1 += f"{' ':16}"

            # 4×(A5) element slots — DETCHEM/CHEMKIN require all four fields.
            # Unused slots must be count 0 (not spaces), or S/G become NaN.
            elem_pairs = list(entry.elements.items())[:4]
            while len(elem_pairs) < 4:
                elem_pairs.append(("", 0))
            elem_str = ""
            for symbol, count in elem_pairs:
                if symbol:
                    elem_str += f"{symbol:<2}{count:>3}"
                else:
                    elem_str += f"{'':2}{0:>3}"
            line1 += elem_str

            # Phase is a single character at column 45 (CHEMKIN/DETCHEM fixed layout).
            phase = (entry.phase or "G").strip()[:1] or "G"
            line1 += phase

            # (E10.0, E10.0, E8.0) Temperatures — match classic thermdata widths
            line1 += f"{entry.t_low:10.2f}{entry.t_high:10.2f}{entry.t_jump:8.2f}"
            # Line number of current entry (1-based)
            line1 = line1.ljust(79, " ")  # Ensure line is 79 characters long before adding line number
            line1 += f"{1:d}" # Line number 1
            output.append(line1)

            # --- Lines 2-4: 14 NASA Coefficients (5 per line, E15.8) ---
            # Combine high range (1-7) and low range (1-7)
            all_coeffs = np.concatenate([
                np.atleast_1d(entry.nasa_high).flatten(),
                np.atleast_1d(entry.nasa_low).flatten()
            ])

            line_number = 2 # Use line number to avoid thinking
            # Chunk into groups of 5 for the 3 lines
            for i in range(0, len(all_coeffs), 5):
                chunk = all_coeffs[i:i + 5]
                coeff_line = ""
                for c in chunk:
                    # Format as 1.23456789E+01 with 15 total characters
                    # Python's 'E' format is close, but we may need to force sign/padding
                    formatted_c = f"{c:15.8E}"
                    coeff_line += formatted_c
                coeff_line = coeff_line.ljust(79, " ")  # Ensure line is 79 characters long
                coeff_line += f"{line_number:d}" # Line number 2,3 or 4
                output.append(coeff_line)
                line_number += 1

        output.append("END")

        return "\n".join(output)




# Gas-phase rate inputs are mole fractions: { 'species_name': x_i, ... }
# Surface inputs are coverages: { 'species_name': theta_i, ... } summing to unity


# --- Test Case ---
if __name__ == "__main__":
    # GRI-Mech 3.0 Coefficients for O2
    # High-temp (1000-5000K)
    o2_nasa_high = [
        3.69757819E+00,  # a1
        6.13519732E-04,  # a2
        -1.25884200E-07, # a3
        1.77528148E-11,  # a4
        -1.13143917E-15, # a5
        -1.23393013E+03, # a6
        3.18916557E+00   # a7
    ]
    # Low-temp (200-1000K)
    o2_nasa_low = [
        3.21293640E+00,  # a1
        1.12748640E-03,  # a2
        -5.75615000E-07, # a3
        1.31387730E-09,  # a4
        -8.76855390E-13, # a5
        -1.00524900E+03, # a6
        6.03473760E+00   # a7
    ]

    o2_entry = SpeciesDatabaseEntry(
        name="O2",
        elements={"O": 2},
        phase="G",
        sigma=0,
        t_low=200.0,
        t_high=5000.0,
        t_jump=1000.0,
        nasa_high=o2_nasa_high,
        nasa_low=o2_nasa_low
    )

    T_std = 298.15
    T_hot = 2000.0

    print(f"--- Manual Entry Testing (O2) ---")
    print(f"At {T_std} K (Low Range):")
    print(f"  Hf: {o2_entry.get_hf(T_std):.2f} J/mol (Expected ~0.00)")
    print(f"  Cp: {o2_entry.get_cp(T_std):.2f} J/(mol·K) (Expected ~29.38)")

    print(f"At {T_hot} K (High Range):")
    print(f"  Cp: {o2_entry.get_cp(T_hot):.2f} J/(mol·K) (Expected ~35.99)")

    # --- Testing Parser with Mock Data ---
    thermdata = open('thermdata').read()
    print(f"\n--- Database Parser Testing ---")
    db = SpeciesDatabase(surface_site='Pd(s)')
    db.init_from_thermdata(thermdata)

    if "O2" in db.species:
        o2_db = db.get_species("O2")
        print(f"Successfully parsed O2 from mock data.")
        print(f"Elements: {o2_db.elements}")
        print(f"Jump Temp: {o2_db.t_jump} K")
        print(f"Hf at 298.15K: {o2_db.get_hf(298.15):.2f} J/mol (Expected ~0.00)")
        print(f"Cp at 298.15K: {o2_db.get_cp(298.15):.2f} J/(mol·K) (Expected ~29.38)")
    else:
        print("Error: O2 not found in database. Check column alignment in mock string.")

    # \t --- Test Reaction Enthalpy---
    print(f"\n--- Reaction Enthalpy Testing ---")
    # Example: H2 + 0.5 O2 -> H2O
    reaction_stoich = {
        "H2": -1,
        "O2": -0.5,
        "H2O": 1
    }
    delta_h = db.get_reaction_enthalpy(reaction_stoich, T_std)
    print(f"Delta H_rxn at {T_std} K: {delta_h:.2f} J/mol (Expected ~-241.8 kJ/mol)")

    # Test if generated themdata can be parsed back correctly and matches original data
    print(f"\n--- Thermdata Generation Testing ---")
    generated_thermdata = db.write_thermdata()
    print(generated_thermdata)
    db_new = SpeciesDatabase(surface_site='Pd(s)')
    db_new.init_from_thermdata(generated_thermdata)
    # Test object deep equality for all species
    for name, entry in db.species.items():
        entry_new = db_new.get_species(name)
        assert entry.elements == entry_new.elements, f"Elements mismatch for {name}"
        assert entry.phase == entry_new.phase, f"Phase mismatch for {name}"
        assert math.isclose(entry.t_low, entry_new.t_low), f"T_low mismatch for {name}"
        assert math.isclose(entry.t_high, entry_new.t_high), f"T_high mismatch for {name}"
        assert math.isclose(entry.t_jump, entry_new.t_jump), f"T_jump mismatch for {name}"
        assert np.allclose(entry.nasa_high, entry_new.nasa_high), f"NASA high coeffs mismatch for {name}"
        assert np.allclose(entry.nasa_low, entry_new.nasa_low), f"NASA low coeffs mismatch for {name}"
    print("Thermdata generation and parsing consistency test passed.")

    # Test updating Hf and S for a species
    print(f"\n--- Updating Hf and S Testing ---")
    original_hf = o2_entry.get_hf(T_std)
    original_hf_at_500 = o2_entry.get_hf(500.0)
    new_hf = -100000.0
    updated_hf = o2_entry.update_hf(new_hf, T_std)  # Set Hf to -100 kJ/mol
    print(f"    Updated Hf at {T_std} K: {updated_hf:.2f} J/mol (Expected -100000.00 J/mol)")
    original_s = o2_entry.get_s(T_std)
    original_s_at_500 = o2_entry.get_s(500.0)
    new_s = 205.0
    updated_s = o2_entry.update_s(new_s, T_std)  # Set S to 205 J/(mol·K)
    print(f"    Updated S at {T_std} K: {updated_s:.2f} J/(mol·K) (Expected 205.00 J/(mol·K))")

    print(f'Difference at different T should be consistent')
    updated_hf_at_500 = o2_entry.get_hf(500.0)
    delta_hf_at_500 = updated_hf_at_500 - original_hf_at_500
    print(f"    Delta Hf at 500 K after update: {delta_hf_at_500:.2f} J/mol (Expected ~{new_hf - original_hf})")
    updated_s_at_500 = o2_entry.get_s(500.0)
    delta_s_at_500 = updated_s_at_500 - original_s_at_500
    print(f"    Delta S at 500 K after update: {delta_s_at_500:.2f} J/(mol·K) (Expected ~{new_s - original_s})")


    # Test molecular weight calculation
    print(f"\n--- Molecular Weight Testing ---")
    o2_mw = db.get_molecular_weight("O2")
    print(f"Molecular weight of O2: {o2_mw:.2f} g/mol (Expected ~32.00 g/mol)")

    # --- Testing Reaction Mechanism Database Parser ---
    print(f"\n--- Reaction Mechanism Database Parser Testing ---")
    dc_fixed_content = open('NOH2mech').read()
    mech_db = SurfaceReactionMechanismDatabase(db, surface_site_density=2.09e-9)
    mech_db.init_from_mechanism_file_content(dc_fixed_content)

    # Get reactants and products of the first reaction
    if mech_db.reactions:
        first_rxn = mech_db.reactions[0]
        print(f"First reaction stoichiometry: {first_rxn.stoichiometry}")
        print(f"Reactants: {first_rxn.reactants()}")
        print(f"Products: {first_rxn.products()}")

    # Test mechanism generation and write to file
    generated_mech = mech_db.write_mechanism_legacy()
    with open('generated_mech.txt', 'w') as f:
        f.write(generated_mech)

    print('\n--- Reaction Enthalpy, Entropy, Gibbs Testing ---')
    rxn = mech_db.reactions[0]
    delta_h = rxn.get_reaction_enthalpy(T_std)
    delta_h_from_db = db.get_reaction_enthalpy(rxn.stoichiometry, T_std)
    delta_s = rxn.get_reaction_entropy(T_std)
    delta_s_from_db = rxn.parent.species_database.get_reaction_entropy(rxn.stoichiometry, T_std)
    delta_g = rxn.get_reaction_gibbs_energy(T_std)
    delta_g_from_db = rxn.parent.species_database.get_reaction_gibbs(rxn.stoichiometry, T_std)

    print(f"Reaction: {rxn.get_equation()}")
    print(f"  Delta H: {delta_h:.2f} J/mol. (From SpeciesDatabase Entry: {delta_h_from_db:.2f} J/mol)")
    print(f"  Delta S: {delta_s:.2f} J/(mol·K) (From SpeciesDatabase Entry: {delta_s_from_db:.2f} J/(mol·K))")
    print(f"  Delta G: {delta_g:.2f} J/mol (From SpeciesDatabase Entry: {delta_g_from_db:.2f} J/mol)")

    # Stick to Arrhenius conversion test
    print(f"\n--- Stick to Arrhenius Conversion Testing ---")
    for rxn in mech_db.reactions:
        if rxn.reaction_type == 'Stick':
            arrhenius = rxn.calculate_arrhenius_from_stick()
            print(rxn.get_equation())
            print(f"Stick: {rxn.kinetics} -> Arrhenius: 'A':{arrhenius['A']:7.3E}, 'beta':{arrhenius['beta']:.3f}, 'Ea':{arrhenius['Ea']:.3f}")


    # Test Arrhenius recomputation from forward reaction and thermodynamics
    print(f"\n--- Arrhenius Recalculation from Forward Reaction Testing ---")
    # CO(s)   >Pd(s)   +CO
    target_reaction_stoich = {
        "CO(s)": -1,
        "Pd(s)": 1,
        "CO": 1
    }
    for rxn in mech_db.reactions:
        if rxn.stoichiometry == target_reaction_stoich:
            print(f"Original Reverse Kinetics: A: {rxn.kinetics['A']:7.3E}, beta: {rxn.kinetics['beta']:.3f}, Ea: {rxn.kinetics['Ea']:.3f}")
            new_kinetics = rxn.recompute_arrhenius_via_regression(T_min=300, T_max=1000, num_pts=10000)
            print(f"Recomputed Reverse Kinetics: A: {new_kinetics['A']:7.3E}, beta: {new_kinetics['beta']:.3f}, Ea: {new_kinetics['Ea']:.3f}")

    print(f"\n--- Thermodynamic Consistency Check for parsing coverage dependent activation energies to cov. dep. formation enthalpies ---")
    # Test coverage dependence parsing (file ε in kJ/mol → stored coverage_dep_hf in J/mol)
    mech_string = """
SURF
STICK
O2      +Pd(s)   +Pd(s)   >O(s)    +O(s)      4.033E-01  0.000     0.000
O(s)    +O(s)    >Pd(s)   +Pd(s)   +O2        6.391E+20 -0.033   324.340
$O(s)                                                    0.000    62.516
$CO(s)                                                   0.000    40.821
CO(s)   +O(s)    >CO2(s)  +Pd(s)              8.410E+18  0.112    84.915
$NO(s)                                                   0.000    20.086
$CO(s)                                                   0.000    52.334
$O(s)                                                    0.000    31.258
END
    """
    spec_db = SpeciesDatabase(surface_site='Pd(s)')
    spec_db.init_from_thermdata(thermdata)
    mech_db = SurfaceReactionMechanismDatabase(spec_db, surface_site_density=2.09e-9)
    mech_db.init_from_mechanism_file_content(mech_string)

    co_cov = spec_db.get_species("CO(s)").coverage_dep_hf
    expected_co_cov = {'NO(s)': 20086.0, 'CO(s)': 31923.5}
    assert set(co_cov.keys()) == set(expected_co_cov.keys()), (
        f"Coverage dependent formation enthalpy keys mismatch for CO(s): {co_cov}"
    )
    for eff, expected_eps in expected_co_cov.items():
        assert abs(co_cov[eff] - expected_eps) < 1e-6, (
            f"Coverage dependent formation enthalpy parsing failed for CO(s)/{eff}: "
            f"{co_cov[eff]} != {expected_eps}"
        )

    o_cov = spec_db.get_species("O(s)").coverage_dep_hf
    expected_o_cov = {'O(s)': 31258.0, 'CO(s)': 20410.5}
    assert set(o_cov.keys()) == set(expected_o_cov.keys()), (
        f"Coverage dependent formation enthalpy keys mismatch for O(s): {o_cov}"
    )
    for eff, expected_eps in expected_o_cov.items():
        assert abs(o_cov[eff] - expected_eps) < 1e-6, (
            f"Coverage dependent formation enthalpy parsing failed for O(s)/{eff}: "
            f"{o_cov[eff]} != {expected_eps}"
        )

    # String round-trip: write (kJ .3F) then re-parse must recover the same J/mol deps.
    mech_string_roundtrip = mech_db.write_mechanism_legacy()
    spec_db_rt = SpeciesDatabase(surface_site='Pd(s)')
    spec_db_rt.init_from_thermdata(thermdata)
    mech_db_rt = SurfaceReactionMechanismDatabase(spec_db_rt, surface_site_density=2.09e-9)
    mech_db_rt.init_from_mechanism_file_content(mech_string_roundtrip)

    for spec_name, expected in (("CO(s)", expected_co_cov), ("O(s)", expected_o_cov)):
        got = spec_db_rt.get_species(spec_name).coverage_dep_hf
        assert set(got.keys()) == set(expected.keys()), (
            f"Round-trip coverage keys mismatch for {spec_name}: {got}"
        )
        for eff, expected_eps in expected.items():
            # Re-parse of .3F kJ values can differ by at most half ULP (0.5 J/mol).
            assert abs(got[eff] - expected_eps) <= _COV_DEP_ROUNDING_TOL_J + 1e-6, (
                f"Mechanism coverage round-trip failed for {spec_name}/{eff}: "
                f"{got[eff]} vs {expected_eps}"
            )

    # Written `$` epsilon fields must be in kJ/mol (same scale as the source file).
    written_eps_lines = [
        line for line in mech_string_roundtrip.splitlines() if line.strip().startswith("$")
    ]
    assert any("62.516" in line for line in written_eps_lines), (
        f"Expected written O(s) coverage barrier 62.516 kJ/mol, got: {written_eps_lines}"
    )
    assert any("40.821" in line for line in written_eps_lines), (
        f"Expected written CO(s) coverage barrier 40.821 kJ/mol, got: {written_eps_lines}"
    )
    print("Coverage dependent ε parse/write round-trip OK.")