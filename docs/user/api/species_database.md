# SpeciesDatabase

Technical API reference for `SpeciesDatabase` and `SpeciesDatabaseEntry` (NASA thermochemistry and optional transport data).

## Overview

`SpeciesDatabase` holds species thermo (and optional moldata transport) keyed by name. Each species is a `SpeciesDatabaseEntry`. Drivers and `SurfaceMechanism` require a database. Concepts and walkthroughs live under Basics; this page is the technical contract.

```python
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase, SpeciesDatabaseEntry
```

---

## SpeciesDatabase

Container for all species entries, file I/O, composition helpers, and equilibrium.

### Public API

| Symbol / method | Role |
| --- | --- |
| `SpeciesDatabase` | Thermo / transport database |
| `init_from_thermdata` | Parse NASA thermdata text |
| `init_from_moldata` | Attach moldata transport to gas species |
| `write_thermdata` / `write_moldata` | Serialize database to DETCHEM text |
| `species_names` | List species names |
| `get_species` / `get_species_index` | Lookup by name |
| `get_surface_species` / `get_surface_species_indexes` | Surface-phase species |
| `get_molecular_weight` | Molecular weight (g/mol) |
| `get_reaction_enthalpy` / `entropy` / `gibbs` / `cp` | Reaction thermo from stoichiometry |
| `mole_to_mass_fractions` / `mass_to_mole_fractions` | Composition conversion |
| `equilibrium_mole_fractions` | Gas-phase equilibrium composition |

Class defaults: `DEFAULT_T_LOW=300.0`, `DEFAULT_T_COMMON=1000.0`, `DEFAULT_T_HIGH=5000.0` (K), used when thermdata has no temperature header.

### Construction

Build from thermdata / moldata strings, or take the database from a packaged mechanism:

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
```

```python
spec_db = SpeciesDatabase(
    surface_site="Pd(s)",
    thermdata_content=open("thermdata").read(),
    moldata_content=open("moldata").read(),  # optional
)
```

`surface_site` must name the vacant-site species present in thermdata. Moldata attaches transport only to **gas** species already in the database.

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `surface_site` | `str` | *(required)* | Vacant surface-site species name in thermdata. |
| `thermdata_content` | `str \| None` | `None` | If set, parse NASA thermdata immediately. |
| `moldata_content` | `str \| None` | `None` | If set, attach moldata transport after thermo. |
| `init_from_thermdata.thermdata_content` | `str` | *(required)* | Full thermdata file text. |
| `init_from_moldata.moldata_content` | `str` | *(required)* | Full moldata file text. |
| `get_species.name` / `get_species_index.name` / `get_molecular_weight.name` | `str` | *(required)* | Species name. |
| `get_reaction_enthalpy.stoichiometry` | `dict[str, float]` | *(required)* | Reaction stoichiometry (negative reactants). |
| `get_reaction_enthalpy.T` | `float` | *(required)* | Temperature (K). Same pattern for entropy / gibbs / cp. |
| `mole_to_mass_fractions.mole_fractions` | `dict[str, float\|str]` | *(required)* | Mole fractions (`*` allowed). |
| `mass_to_mole_fractions.mass_fractions` | `dict[str, float\|str]` | *(required)* | Mass fractions (`*` allowed). |
| `equilibrium_mole_fractions.gas_species` | `list[str]` | *(required)* | Gas species names to equilibrate. |
| `equilibrium_mole_fractions.mole_fractions` | `dict[str, float\|str]` | *(required)* | Initial mole fractions. |
| `equilibrium_mole_fractions.T` | `float` | *(required)* | Equilibrium temperature (K). |
| `equilibrium_mole_fractions.p` | `float` | *(required)* | Equilibrium pressure (Pa). |
| `equilibrium_mole_fractions.threshold` | `float \| int` | `1e-20` | Numerical cutoff for species amounts. |
| `equilibrium_mole_fractions.p0` | `float` | `Constants.atm` (101325 Pa) | Reference pressure. |
| `equilibrium_mole_fractions.max_iterations` | `int` | `200` | Solver iteration limit. |

### Running

```python
eq = spec_db.equilibrium_mole_fractions(
    gas_species=["CO", "CO2", "H2", "H2O", "N2"],
    mole_fractions={"CO": 0.1, "H2": 0.4, "N2": "*"},
    T=500.0,
    p=1.0e5,
)
```

---

## SpeciesDatabaseEntry

Per-species NASA polynomial entry returned by `get_species`. Also holds optional `transportData` after moldata load and optional `coverage_dep_hf` coverage enthalpy terms.

### Public API

| Symbol / method | Role |
| --- | --- |
| `SpeciesDatabaseEntry` | One species’ thermo record |
| `get_hf` / `get_s` / `get_cp` / `get_gf` | Enthalpy, entropy, heat capacity, Gibbs (vs T) |
| `update_hf` / `update_s` | Shift NASA a6 / a7 to hit a target H or S |
| `c_i_std` | Standard concentration (gas or surface) |
| `concentration_mol_cm3` | Gas concentration from mole fraction |
| `invalidate_cache` | Clear cached thermo evaluations |

Return units: `get_hf` / `get_gf` in J/mol; `get_s` / `get_cp` in J/(mol·K).

### Construction

Usually obtained from the database rather than built by hand:

```python
sp = spec_db.get_species("CO")
```

You can construct an entry directly when editing thermo programmatically:

```python
entry = SpeciesDatabaseEntry(
    name="CO",
    elements={"C": 1, "O": 1},
    phase="G",
    t_low=300.0,
    t_high=5000.0,
    t_jump=1000.0,
    nasa_high=[...],  # 7 coeffs
    nasa_low=[...],
    sigma=0,
)
```

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `name` | `str` | *(required)* | Species name (DETCHEM 8-char style). |
| `elements` | `dict[str, int]` | *(required)* | Element symbol → count. |
| `phase` | `str` | *(required)* | `'G'` (gas) or `'S'` (surface). |
| `t_low` | `float` | *(required)* | Low-T NASA range start (K). |
| `t_high` | `float` | *(required)* | High-T NASA range end (K). |
| `t_jump` | `float` | *(required)* | NASA mid-range break temperature (K). |
| `nasa_high` | `list[float]` | *(required)* | Seven high-T NASA coefficients. |
| `nasa_low` | `list[float]` | *(required)* | Seven low-T NASA coefficients. |
| `sigma` | `int` | `0` | Surface site occupancy (surface species). |
| `get_hf.T` / `get_s.T` / `get_cp.T` / `get_gf.T` | `float \| ndarray` | *(required)* | Temperature(s) for thermo evaluation. |
| `update_hf.hf_target` | `float` | *(required)* | Target enthalpy (J/mol) at `T`. |
| `update_hf.T` | `float` | `Constants.T_std` (298.15 K) | Temperature for the enthalpy shift. |
| `update_s.s_target` | `float` | *(required)* | Target entropy (J/(mol·K)) at `T`. |
| `update_s.T` | `float` | `Constants.T_std` (298.15 K) | Temperature for the entropy shift. |
| `c_i_std.surface_site_density` | `float \| None` | `None` | Site density (mol/cm²); required for surface species. |
| `c_i_std.T` | `float` | `Constants.T_std` | Temperature for standard concentration. |
| `concentration_mol_cm3.mole_fraction` | `float` | *(required)* | Gas mole fraction (gas species only). |
| `concentration_mol_cm3.T` | `float` | *(required)* | Temperature (K). |
| `concentration_mol_cm3.p` | `float` | *(required)* | Pressure (Pa). |
| `transportData.geometry_index` | `1 \| 2 \| 3` | *(from moldata)* | 1 linear, 2 nonlinear, 3 spherical. |
| `transportData.lennard_jones_potential_well_depth` | `float` | *(from moldata)* | ε/k_B (K). |
| `transportData.lennard_jones_collision_diameter` | `float` | *(from moldata)* | σ (Å). |
| `transportData.dipole_moment` | `float` | *(from moldata)* | μ (Debye). |
| `transportData.polarizability` | `float` | *(from moldata)* | α (Å³). |
| `transportData.rotational_relaxation_collision_number` | `float` | *(from moldata)* | Z_rot at 298 K. |
| `transportData.comment` | `str \| None` | *(from moldata)* | Free-text comment. |

### Running

```python
sp = spec_db.get_species("CO")
sp.get_hf(298.15)
sp.get_s(298.15)
sp.get_cp(298.15)
```

---

## Related

- [SpeciesDatabase](../basics/species_database.md) — concepts and usage
- [SurfaceMechanism](surface_mechanism.md)
- [Packaged Mechanisms](packaged_mechanisms.md)
