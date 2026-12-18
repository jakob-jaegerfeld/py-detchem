# SurfaceMechanism

Technical API reference for `SurfaceMechanism`, `SurfaceReactionEntry`, and pack `SurfaceMechanismMetadata`.

## Overview

`SurfaceMechanism` holds surface reactions and site density together with a `SpeciesDatabase`. Each elementary step is a `SurfaceReactionEntry` (Arrhenius or Stick). After `load`, pack info is available as `SurfaceMechanismMetadata`. Concepts and walkthroughs live under Basics; this page is the technical contract.

```python
from detchem.Kinetics.SurfaceMechanism import (
    SurfaceMechanism,
    SurfaceReactionEntry,
    SurfaceMechanismMetadata,
)
```

Equation lookups accept `+` / `>` only (no `=`). Species names in equations are limited to 8 characters (DETCHEM style).

---

## SurfaceMechanism

Mechanism container: load/list packs, parse/write mechanism files, look up reactions, check thermodynamic consistency.

### Public API

| Symbol / method | Role |
| --- | --- |
| `SurfaceMechanism` | Surface kinetics + linked species database |
| `list` / `load` | Discover and load packaged catalog IDs |
| `as_surface_dict` | `{metadata.surface_name: self}` for drivers |
| `init_from_mechanism_file_path` / `init_from_mechanism_file_content` | Parse a DETCHEM mechanism |
| `write_mechanism_legacy` | Serialize to DETCHEM mechanism text |
| `add_reaction` | Append a `SurfaceReactionEntry` |
| `get_reaction` / `get_reaction_index` | Lookup by stoichiometry |
| `get_reaction_from_equation` / `get_reaction_index_from_equation` | Lookup by equation string |
| `get_reverse_reaction` | Find the reverse of a given entry |
| `separate_fwd_and_rev_reactions` | Split forward / reverse lists |
| `is_mechanism_thermodynamically_consistent` | Consistency check over a T window |

Attributes: `reactions`, `surface_site_density`, `species_database`, `metadata` (`None` until `load`).

### Construction

```python
mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
print(mech.metadata.id, mech.metadata.doi)
```

```python
mech = SurfaceMechanism(
    species_database=spec_db,
    surface_site_density=2.60e-9,  # mol/cm²
    mechanism_file_content=open("mechanism").read(),  # optional; parses immediately
)
# or:
mech.init_from_mechanism_file_path("mechanism")
```

`as_surface_dict()` requires `metadata` (use after `load`).

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `species_database` | `SpeciesDatabase` | *(required)* | Thermo database linked to the mechanism. |
| `surface_site_density` | `float` | *(required)* | Site density (mol/cm²). |
| `mechanism_file_content` | `str \| None` | `None` | If set, parse mechanism text in the constructor. |
| `load.name` | `str` | *(required)* | Packaged catalog ID (see [Packaged Mechanisms](packaged_mechanisms.md)). |
| `init_from_mechanism_file_path.mechanism_file_path` | `str` | *(required)* | Path to a DETCHEM mechanism file. |
| `init_from_mechanism_file_path.allow_thermodynamic_inconsistencies` | `bool` | `False` | Allow parsing despite thermo inconsistencies. |
| `init_from_mechanism_file_path.ignore_small_cov_deps` | `bool` | `False` | Drop \|ε\| < 0.5 kJ/mol when resolving `$` coverage lines. |
| `init_from_mechanism_file_content.mechanism_file_content` | `str` | *(required)* | Mechanism file text. |
| `init_from_mechanism_file_content.allow_thermodynamic_inconsistencies` | `bool` | `False` | Same as path-based init. |
| `init_from_mechanism_file_content.ignore_small_cov_deps` | `bool` | `False` | Same as path-based init. |
| `add_reaction.reaction` | `SurfaceReactionEntry` | *(required)* | Reaction to append. |
| `get_reaction.stoichiometry` | `dict[str, float]` | *(required)* | Exact stoichiometry match. |
| `get_reaction_from_equation.equation` | `str` | *(required)* | Reaction equation string (`>` form). |
| `get_reverse_reaction.reaction` | `SurfaceReactionEntry` | *(required)* | Forward reaction whose reverse is sought. |
| `is_mechanism_thermodynamically_consistent.T_min` | `float` | `300` | Lower T for consistency check (K). |
| `is_mechanism_thermodynamically_consistent.T_max` | `float` | `1000` | Upper T for consistency check (K). |
| `is_mechanism_thermodynamically_consistent.abs_tol` | `float` | `1e-8` | Absolute tolerance. |
| `is_mechanism_thermodynamically_consistent.rel_tol` | `float` | `1e-3` | Relative tolerance. |

### Running

```python
mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
print(mech.write_mechanism_legacy()[:200])
ok = mech.is_mechanism_thermodynamically_consistent()
```

---

## SurfaceReactionEntry

One elementary step owned by a `SurfaceMechanism` (`reaction_type` `'Arrhenius'` or `'Stick'`).

### Public API

| Symbol / method | Role |
| --- | --- |
| `SurfaceReactionEntry` | One elementary step |
| `reactants` / `products` | Stoichiometry subsets |
| `get_equation` | DETCHEM equation string |
| `get_arrhenius_kinetics` | Kinetics as Arrhenius (`A`, `beta`, `Ea`) |
| `calculate_arrhenius_from_stick` / `change_to_arrhenius` | Stick → Arrhenius |
| `add_coverage_dependency` | Coverage ε / μ terms |
| `F_cp` | Concentration factor |
| `thermodynamically_consistent_reverse_rate_constant` | Reverse k from thermo |
| `recompute_arrhenius_via_regression` | Refit Arrhenius over a T window |
| `recompute_arrhenius_from_forward_and_thermodynamics` | Reverse from forward + thermo |
| `get_activation_enthalpy` / `entropy` / `gibbs_energy` | Barrier thermo |
| `get_reaction_enthalpy` / `entropy` / `gibbs_energy` | Reaction thermo via parent DB |

### Construction

Usually obtained from the mechanism:

```python
rxn = mech.get_reaction_from_equation("CO + Ni(s) > CO(s)")
```

Or built and appended:

```python
rxn = SurfaceReactionEntry(
    stoichiometry={"CO": -1, "Ni(s)": -1, "CO(s)": 1},
    reaction_type="Arrhenius",
    kinetics={"A": 1.0e13, "beta": 0.0, "Ea": 0.0},
    parent=mech,
)
mech.add_reaction(rxn)
```

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `stoichiometry` | `dict[str, float]` | *(required)* | Species → coeff (negative reactants). |
| `reaction_type` | `"Arrhenius" \| "Stick"` | *(required)* | Rate-law form. |
| `kinetics.A` | `float` | *(Arrhenius)* | Pre-exponential factor. |
| `kinetics.S0` | `float` | *(Stick)* | Sticking coefficient. |
| `kinetics.beta` | `float` | `0` in formulas if omitted | Temperature exponent. |
| `kinetics.Ea` | `float` | *(required in kinetics)* | Activation energy (J/mol). |
| `parent` | `SurfaceMechanism` | *(required)* | Owning mechanism. |
| `add_coverage_dependency.species_name` | `str` | *(required)* | Coverage-dependent species. |
| `add_coverage_dependency.epsilon` | `float \| None` | `None` | Enthalpy coverage parameter (→ species `coverage_dep_hf`). |
| `add_coverage_dependency.mu` | `float \| None` | `None` | Reaction-order coverage parameter. |
| `F_cp.T` | `float` | `298.15` | Temperature for concentration factor. |
| `thermodynamically_consistent_reverse_rate_constant.T` | `float` | *(required)* | Temperature (K). |
| `recompute_arrhenius_via_regression.T_min` | `float` | `300` | Fit window start (K). |
| `recompute_arrhenius_via_regression.T_max` | `float` | `1000` | Fit window end (K). |
| `recompute_arrhenius_via_regression.num_pts` | `int` | `100` | Number of fit points. |
| `recompute_arrhenius_via_regression.update_self` | `bool` | `True` | Write fitted kinetics onto the entry. |
| `recompute_arrhenius_from_forward_and_thermodynamics.T` | `float` | `298.15` | Temperature for reverse update (K). |
| `recompute_arrhenius_from_forward_and_thermodynamics.update_self` | `bool` | `False` | Whether to mutate the entry. |
| `get_activation_entropy.T` / `get_activation_gibbs_energy.T` | `float` | *(required)* | Temperature (K). |
| `get_reaction_enthalpy.T` / `entropy.T` / `gibbs_energy.T` | `float` | *(required)* | Temperature (K). |

### Running

```python
rxn = mech.get_reaction_from_equation("CO + Ni(s) > CO(s)")
print(rxn.get_arrhenius_kinetics())
print(rxn.get_activation_enthalpy())
```

---

## SurfaceMechanismMetadata

Frozen dataclass attached as `mech.metadata` after `SurfaceMechanism.load`.

### Public API

| Field | Role |
| --- | --- |
| `id` | Catalog ID |
| `surface_name` | Surface label for drivers / `as_surface_dict` |
| `surface_site` | Vacant-site species name |
| `surface_site_density` | Site density (mol/cm²) |
| `author` | Citation author string |
| `doi` | DOI of the source publication |

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `metadata.id` | `str` | *(after `load`)* | Catalog ID. |
| `metadata.surface_name` | `str` | *(after `load`)* | Surface / mechanism label for drivers. |
| `metadata.surface_site` | `str` | *(after `load`)* | Vacant-site species name. |
| `metadata.surface_site_density` | `float` | *(after `load`)* | Site density (mol/cm²). |
| `metadata.author` | `str` | *(after `load`)* | Citation author string. |
| `metadata.doi` | `str` | *(after `load`)* | DOI of the source publication. |

---

## Related

- [SurfaceMechanism](../basics/surface_mechanism.md) — concepts and usage
- [SpeciesDatabase](species_database.md)
- [Packaged Mechanisms](packaged_mechanisms.md)
- [Energy diagrams](energy_diagram.md)
