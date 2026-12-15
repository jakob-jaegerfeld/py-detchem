"""Validity checks for SurfaceMechanism instances."""

from __future__ import annotations

import math
from typing import Dict, List, Tuple, TYPE_CHECKING

import numpy as np

from detchem.DETCHEM_GLOBALS import Constants

if TYPE_CHECKING:
    from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism


def check_surface_mechanism_validity(
    mechanism: "SurfaceMechanism",
    T_min: float = 300,
    T_max: float = 1000,
    T_ref: float | None = None,
    abs_tol: float = 1e-8,
    rel_tol: float = 1e-3,
) -> bool:
    """
    Run mechanism and thermo sanity checks; print one summary; never raise for failed checks.

    Returns True only if every check passes.

    :param mechanism: SurfaceMechanism instance to validate
    :param T_min: Lower temperature bound (K) for thermodynamic-consistency regression
        and for the positive-Cp grid (clipped to each species' NASA range)
    :param T_max: Upper temperature bound (K) for thermodynamic-consistency regression
        and for the positive-Cp grid (clipped to each species' NASA range)
    :param T_ref: Reference temperature (K) for the positive-entropy check; defaults to
        ``Constants.T_std`` when ``None``
    :param abs_tol: Absolute tolerance for continuity, Arrhenius-parameter, and balance
        comparisons
    :param rel_tol: Relative tolerance for continuity and Arrhenius-parameter comparisons
    """
    if T_ref is None:
        T_ref = Constants.T_std

    results: List[Tuple[str, bool, str]] = []
    species_map = mechanism.species_database.species
    n_species = len(species_map)
    n_reactions = len(mechanism.reactions)
    R = Constants.R

    # 1) Positive absolute entropy (exclude vacant surface site species)
    surface_site_name = mechanism.species_database.surface_site
    bad_entropy: List[str] = []
    n_entropy_checked = 0
    for name, sp in species_map.items():
        if name == surface_site_name:
            continue
        n_entropy_checked += 1
        try:
            s_val = float(sp.get_s(T_ref))
        except Exception as exc:
            bad_entropy.append(f"{name} (error: {exc})")
            continue
        if not (s_val > 0.0):
            bad_entropy.append(name)
    if not bad_entropy:
        detail = f"({n_entropy_checked} species)"
    else:
        n_bad = len(bad_entropy)
        noun = "species has a negative entropy" if n_bad == 1 else "species have negative entropies"
        shown = ", ".join(bad_entropy[:5])
        suffix = "..." if n_bad > 5 else ""
        detail = f"({n_bad} {noun}: {shown}{suffix})"
    results.append(("positive_entropy", len(bad_entropy) == 0, detail))

    # 2) NASA continuity at t_jump (value and slope proxies)
    bad_continuity: List[str] = []
    for name, sp in species_map.items():
        try:
            T = float(sp.t_jump)
            issues: List[str] = []
            a_low = np.asarray(sp.nasa_low, dtype=float).reshape(7)
            a_high = np.asarray(sp.nasa_high, dtype=float).reshape(7)
            if not np.all(np.isfinite(a_low)):
                issues.append("non-finite low coeffs")
            if not np.all(np.isfinite(a_high)):
                issues.append("non-finite high coeffs")
            if issues:
                bad_continuity.append(f"{name} ({', '.join(issues)})")
                continue

            # Horner forms matching SpeciesDatabaseEntry.get_cp / get_hf / get_s
            cp_l = float(R * (a_low[0] + T * (a_low[1] + T * (a_low[2] + T * (a_low[3] + T * a_low[4])))))
            cp_h = float(R * (a_high[0] + T * (a_high[1] + T * (a_high[2] + T * (a_high[3] + T * a_high[4])))))
            hf_l = float(
                R
                * (
                    a_low[5]
                    + T
                    * (
                        a_low[0]
                        + T
                        * (a_low[1] / 2 + T * (a_low[2] / 3 + T * (a_low[3] / 4 + T * a_low[4] / 5)))
                    )
                )
            )
            hf_h = float(
                R
                * (
                    a_high[5]
                    + T
                    * (
                        a_high[0]
                        + T
                        * (
                            a_high[1] / 2
                            + T * (a_high[2] / 3 + T * (a_high[3] / 4 + T * a_high[4] / 5))
                        )
                    )
                )
            )
            s_l = float(
                R
                * (
                    a_low[6]
                    + a_low[0] * math.log(T)
                    + T * (a_low[1] + T * (a_low[2] / 2 + T * (a_low[3] / 3 + T * a_low[4] / 4)))
                )
            )
            s_h = float(
                R
                * (
                    a_high[6]
                    + a_high[0] * math.log(T)
                    + T
                    * (a_high[1] + T * (a_high[2] / 2 + T * (a_high[3] / 3 + T * a_high[4] / 4)))
                )
            )
            dcp_l = float(R * (a_low[1] + T * (2 * a_low[2] + T * (3 * a_low[3] + T * 4 * a_low[4]))))
            dcp_h = float(
                R * (a_high[1] + T * (2 * a_high[2] + T * (3 * a_high[3] + T * 4 * a_high[4])))
            )
            cps_l, cps_h = cp_l / T, cp_h / T  # dS/dT = Cp/T

            for prop, lo, hi in (
                ("Cp", cp_l, cp_h),
                ("H", hf_l, hf_h),
                ("S", s_l, s_h),
                ("dCp/dT", dcp_l, dcp_h),
                ("Cp/T", cps_l, cps_h),
            ):
                if not math.isclose(lo, hi, abs_tol=abs_tol, rel_tol=rel_tol):
                    issues.append(prop)
            if issues:
                bad_continuity.append(f"{name} ({', '.join(issues)})")
        except Exception as exc:
            bad_continuity.append(f"{name} (error: {exc})")
    if not bad_continuity:
        detail = f"({n_species} species)"
    else:
        n_bad = len(bad_continuity)
        noun = (
            "species has a discontinuity in its NASA polynomials"
            if n_bad == 1
            else "species have discontinuities in their NASA polynomials"
        )
        shown = ", ".join(bad_continuity[:5])
        suffix = "..." if n_bad > 5 else ""
        detail = f"({n_bad} {noun}: {shown}{suffix})"
    results.append(("nasa_continuity", len(bad_continuity) == 0, detail))

    # 3) Thermodynamic consistency — same comparison as
    # is_mechanism_thermodynamically_consistent, but collect all failing pairs
    inconsistent_indices: List[int] = []
    for i, rxn in enumerate(mechanism.reactions):
        try:
            current_kinetics = rxn.get_arrhenius_kinetics()
            recomputed_kinetics = rxn.recompute_arrhenius_via_regression(
                T_min=T_min, T_max=T_max, update_self=False
            )
            for param in ["A", "beta", "Ea"]:
                if not math.isclose(
                    current_kinetics[param],
                    recomputed_kinetics[param],
                    abs_tol=abs_tol,
                    rel_tol=rel_tol,
                ):
                    inconsistent_indices.append(i)
                    break
        except Exception:
            inconsistent_indices.append(i)

    inconsistent_pair_labels: List[str] = []
    seen_pairs: set = set()
    for i in inconsistent_indices:
        rev_stoich = {s: -c for s, c in mechanism.reactions[i].stoichiometry.items()}
        j = None
        for k, other in enumerate(mechanism.reactions):
            if other.stoichiometry == rev_stoich:
                j = k
                break
        pair_key = frozenset([i] if j is None else [i, j])
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)
        if j is None:
            inconsistent_pair_labels.append(str(i))
        else:
            inconsistent_pair_labels.append(f"{min(i, j)}/{max(i, j)}")

    if not inconsistent_pair_labels:
        detail = f"({n_reactions} reactions)"
    else:
        n_bad = len(inconsistent_pair_labels)
        noun = (
            "reaction pair is thermodynamically inconsistent"
            if n_bad == 1
            else "reaction pairs are thermodynamically inconsistent"
        )
        shown = ", ".join(inconsistent_pair_labels[:10])
        suffix = "..." if n_bad > 10 else ""
        detail = f"({n_bad} {noun}: {shown}{suffix})"
    results.append(
        ("thermodynamic_consistency", len(inconsistent_indices) == 0, detail)
    )

    # 4) Reverse reaction present
    stoich_set = {
        frozenset((s, c) for s, c in rxn.stoichiometry.items()) for rxn in mechanism.reactions
    }
    missing_reverse: List[str] = []
    for rxn in mechanism.reactions:
        rev_key = frozenset((s, -c) for s, c in rxn.stoichiometry.items())
        if rev_key not in stoich_set:
            missing_reverse.append(rxn.get_equation().strip())
    if not missing_reverse:
        detail = f"({n_reactions} reactions)"
    else:
        shown = ", ".join(missing_reverse[:5])
        suffix = "..." if len(missing_reverse) > 5 else ""
        detail = f"({len(missing_reverse)} reactions missing reverse: {shown}{suffix})"
    results.append(("reverse_pairs", len(missing_reverse) == 0, detail))

    # 5) Positive heat capacity on a T grid (exclude vacant surface site species)
    bad_cp: List[str] = []
    n_cp_checked = 0
    for name, sp in species_map.items():
        if name == surface_site_name:
            continue
        n_cp_checked += 1
        try:
            t0 = max(float(sp.t_low), float(T_min))
            t1 = min(float(sp.t_high), float(T_max))
            if not (t0 < t1):
                t0, t1 = float(sp.t_low), float(sp.t_high)
            grid = np.linspace(t0, t1, num=11)
            cps = np.asarray(sp.get_cp(grid), dtype=float)
            if np.any(~np.isfinite(cps)) or np.any(cps <= 0.0):
                bad_cp.append(name)
        except Exception as exc:
            bad_cp.append(f"{name} (error: {exc})")
    if not bad_cp:
        detail = f"({n_cp_checked} species)"
    else:
        n_bad = len(bad_cp)
        noun = "species has a negative Cp value" if n_bad == 1 else "species have negative Cp values"
        shown = ", ".join(bad_cp[:5])
        suffix = "..." if n_bad > 5 else ""
        detail = f"({n_bad} {noun}: {shown}{suffix})"
    results.append(("positive_cp", len(bad_cp) == 0, detail))

    # 6) Element balance
    unbalanced_elements: List[str] = []
    for rxn in mechanism.reactions:
        try:
            element_delta: Dict[str, float] = {}
            missing = False
            for sp_name, nu in rxn.stoichiometry.items():
                if sp_name not in species_map:
                    missing = True
                    break
                for elem, count in species_map[sp_name].elements.items():
                    element_delta[elem] = element_delta.get(elem, 0.0) + nu * count
            if missing:
                unbalanced_elements.append(f"{rxn.get_equation().strip()} (missing species)")
                continue
            if any(abs(v) > abs_tol for v in element_delta.values()):
                unbalanced_elements.append(rxn.get_equation().strip())
        except Exception as exc:
            unbalanced_elements.append(f"{rxn.get_equation().strip()} (error: {exc})")
    if not unbalanced_elements:
        detail = f"({n_reactions} reactions)"
    else:
        shown = ", ".join(unbalanced_elements[:5])
        suffix = "..." if len(unbalanced_elements) > 5 else ""
        detail = f"({len(unbalanced_elements)} reactions: {shown}{suffix})"
    results.append(("element_balance", len(unbalanced_elements) == 0, detail))

    # 7) Surface site balance
    unbalanced_sites: List[str] = []
    for rxn in mechanism.reactions:
        try:
            site_delta = 0.0
            missing = False
            for sp_name, nu in rxn.stoichiometry.items():
                if sp_name not in species_map:
                    missing = True
                    break
                site_delta += nu * float(species_map[sp_name].sigma)
            if missing:
                unbalanced_sites.append(f"{rxn.get_equation().strip()} (missing species)")
                continue
            if abs(site_delta) > abs_tol:
                unbalanced_sites.append(rxn.get_equation().strip())
        except Exception as exc:
            unbalanced_sites.append(f"{rxn.get_equation().strip()} (error: {exc})")
    if not unbalanced_sites:
        detail = f"({n_reactions} reactions)"
    else:
        shown = ", ".join(unbalanced_sites[:5])
        suffix = "..." if len(unbalanced_sites) > 5 else ""
        detail = f"({len(unbalanced_sites)} reactions: {shown}{suffix})"
    results.append(("site_balance", len(unbalanced_sites) == 0, detail))

    # 8) Species in reactions exist in species database
    missing_species: List[str] = []
    seen_missing: set = set()
    for rxn in mechanism.reactions:
        for sp_name in rxn.stoichiometry:
            if sp_name not in species_map and sp_name not in seen_missing:
                seen_missing.add(sp_name)
                missing_species.append(sp_name)
    if not missing_species:
        detail = f"({n_reactions} reactions)"
    else:
        shown = ", ".join(missing_species[:5])
        suffix = "..." if len(missing_species) > 5 else ""
        detail = f"({len(missing_species)} species: {shown}{suffix})"
    results.append(("species_coverage", len(missing_species) == 0, detail))

    # 9) Stick coefficient bounds
    bad_stick: List[str] = []
    stick_count = 0
    for rxn in mechanism.reactions:
        if rxn.reaction_type != "Stick":
            continue
        stick_count += 1
        try:
            s0 = float(rxn.kinetics.get("S0", float("nan")))
            if not (0.0 < s0 <= 1.0):
                bad_stick.append(rxn.get_equation().strip())
        except Exception as exc:
            bad_stick.append(f"{rxn.get_equation().strip()} (error: {exc})")
    if not bad_stick:
        detail = f"({stick_count} stick reactions)"
    else:
        shown = ", ".join(bad_stick[:5])
        suffix = "..." if len(bad_stick) > 5 else ""
        detail = f"({len(bad_stick)} reactions: {shown}{suffix})"
    results.append(("stick_bounds", len(bad_stick) == 0, detail))

    # 10) NASA temperature window
    bad_window: List[str] = []
    for name, sp in species_map.items():
        try:
            t_low, t_jump, t_high = float(sp.t_low), float(sp.t_jump), float(sp.t_high)
            coeffs_ok = np.all(np.isfinite(np.asarray(sp.nasa_low, dtype=float))) and np.all(
                np.isfinite(np.asarray(sp.nasa_high, dtype=float))
            )
            if not (t_low < t_jump < t_high and coeffs_ok):
                bad_window.append(name)
        except Exception as exc:
            bad_window.append(f"{name} (error: {exc})")
    if not bad_window:
        detail = f"({n_species} species)"
    else:
        shown = ", ".join(bad_window[:5])
        suffix = "..." if len(bad_window) > 5 else ""
        detail = f"({len(bad_window)} species: {shown}{suffix})"
    results.append(("nasa_temperature_window", len(bad_window) == 0, detail))

    # 11) No duplicate stoichiometries
    duplicates: List[str] = []
    seen_stoich: Dict[frozenset, str] = {}
    for rxn in mechanism.reactions:
        key = frozenset((s, c) for s, c in rxn.stoichiometry.items())
        eq = rxn.get_equation().strip()
        if key in seen_stoich:
            duplicates.append(eq)
        else:
            seen_stoich[key] = eq
    if not duplicates:
        detail = f"({n_reactions} reactions)"
    else:
        shown = ", ".join(duplicates[:5])
        suffix = "..." if len(duplicates) > 5 else ""
        detail = f"({len(duplicates)} duplicates: {shown}{suffix})"
    results.append(("no_duplicate_stoichiometries", len(duplicates) == 0, detail))

    # Single summary print:
    # core checks always shown; later structural checks only when they fail.
    always_print = {
        "positive_entropy",
        "nasa_continuity",
        "thermodynamic_consistency",
        "reverse_pairs",
        "positive_cp",
    }
    print("SurfaceMechanism validity check")
    n_failed = 0
    for name, passed, detail in results:
        if not passed:
            n_failed += 1
        if passed and name not in always_print:
            continue
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name} {detail}")

    return n_failed == 0
