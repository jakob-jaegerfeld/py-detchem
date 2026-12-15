# SpeciesDatabase

`SpeciesDatabase` holds NASA thermochemistry (and optional transport data from moldata) keyed by species name. Drivers and [`SurfaceMechanism`](surface_mechanism.md) both require it.

## Obtain a database

### From a packaged mechanism

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
```

See [Packaged Mechanisms](../utils/packaged_mechanisms.md) for available catalog IDs.

### From files

```python
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase

spec_db = SpeciesDatabase(
    surface_site="Pd(s)",  # vacancy/site species name in thermdata
    thermdata_content=open("thermdata").read(),
    moldata_content=open("moldata").read(),  # optional; needed for full driver export
)
```

`surface_site` must match a species in thermdata. Moldata attaches transport properties to **gas** species that are already present in thermdata.

## Look up species and thermo

`get_species(name)` returns a `SpeciesDatabaseEntry` (there is no separate `Species` class):

```python
sp = spec_db.get_species("CO")
sp.get_hf(298.15)   # enthalpy, J/mol
sp.get_s(298.15)    # entropy, J/(mol·K)
sp.get_cp(298.15)   # heat capacity, J/(mol·K)
sp.get_gf(298.15)   # Gibbs free energy, J/mol
```

Temperature `T` is required (scalar or array).

Listing helpers:

```python
spec_db.species_names()
spec_db.get_surface_species()  # phase == 'S'
```

## Reaction and composition helpers

Stoichiometry uses product coefficients positive and reactant coefficients negative:

```python
stoich = {"H2": -1, "O2": -0.5, "H2O": 1}
spec_db.get_reaction_enthalpy(stoich, T=298.15)  # J/mol
spec_db.get_reaction_entropy(stoich, T=298.15)
spec_db.get_reaction_gibbs(stoich, T=298.15)
spec_db.get_reaction_cp(stoich, T=298.15)

spec_db.get_molecular_weight("O2")  # g/mol
spec_db.mole_to_mass_fractions({"H2": 0.5, "O2": 0.5})
spec_db.mass_to_mole_fractions({"H2": 0.11, "O2": 0.89})
```

`equilibrium_mole_fractions(...)` can estimate gas-phase equilibrium compositions in Python; for production equilibrium runs prefer the [Equil](../guides/equil.md) driver.

## Round-trip for drivers

When a driver renders simulation inputs it calls:

```python
spec_db.write_thermdata()  # str — all species
spec_db.write_moldata()    # str — gas species with transport data
```

`write_moldata()` requires transport data on every gas species, so pass `moldata_content` when constructing the database if you need to run simulations.

## Related

- [SurfaceMechanism](surface_mechanism.md) — surface kinetics on top of a `SpeciesDatabase`
- [Packaged Mechanisms](../utils/packaged_mechanisms.md) — catalog IDs and publications
- [Running Simulations](running_simulations.md) — `.run()`, results, and caching
- [Surfprobe guide](../guides/surfprobe.md) — end-to-end example using `mech.species_database`
