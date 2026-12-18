# SurfaceMechanism

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`surface_mechanism.ipynb`](../notebooks/surface_mechanism.ipynb)

`SurfaceMechanism` holds surface kinetics (reactions and site density) on top of a [`SpeciesDatabase`](species_database.md). Drivers and utilities such as energy diagrams use it together with that database.

## Packaged mechanisms

py-detchem ships selected surface mechanisms that can be loaded without managing file paths:

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

for name in SurfaceMechanism.list():
    mech = SurfaceMechanism.load(name)
    print(name, mech.metadata.surface_name, len(mech.reactions))

mech = SurfaceMechanism.load(SurfaceMechanism.list()[0])
print(mech.metadata)  # publication / catalog metadata
```

See [Packaged Mechanisms](../utils/packaged_mechanisms.md) for the full list of available mechanisms and the corresponding original publications.

## Manual construction

!!! note
    At present, `SurfaceMechanism` can only **parse and write** the legacy DETCHEM Chemkin-style
    (fixed-column) surface mechanism format.
    The modern tag-based DETCHEM reaction syntax is not supported yet.
For the manual creation of a `SurfaceMechanism`, first initialize the `SpeciesDatabase` from the thermdata file.
Then you can create a `SurfaceMechanism` instance from the `SpeciesDatabase`, the surface site densitiy of the catalyst and 
the mechanism file which contains the fixed-width reaction mechanism.

```python
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

spec_db = SpeciesDatabase(
    surface_site="Pd(s)",
    thermdata_content=open("path_to_thermdata_file").read(),
    moldata_content=open("path_to_moldata_file").read(),
)
mech = SurfaceMechanism(
    species_database=spec_db,
    surface_site_density=2.09e-9,  # mol/cm²
    mechanism_file_content=open("path_to_mechanism_file").read(),
)
```

## Inspect reactions

`mech.reactions` is a list of `SurfaceReactionEntry` objects.
You can access a reaction in several ways:

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")

rxn = mech.reactions[0]
rxn = mech.get_reaction_from_equation("Ni + CO2-Ni > O-Ni + CO-Ni")  # '>' only; '=' not accepted
rxn = mech.get_reaction({"Ni": -1, "CO2-Ni": -1, "O-Ni": 1, "CO-Ni": 1})
rxn_idx = mech.get_reaction_index({"Ni": -1, "CO2-Ni": -1, "O-Ni": 1, "CO-Ni": 1})
rxn = mech.reactions[rxn_idx]

reverse_rxn = mech.get_reverse_reaction(rxn)
```

### `SurfaceReactionEntry` fields

| Field | Meaning |
|---|---|
| `stoichiometry` | `dict[str, float]` — product coefficients positive, reactant coefficients negative |
| `reaction_type` | `'Arrhenius'` or `'Stick'` |
| `kinetics` | parameter dict (see below); in memory `Ea` is **J/mol** (files use kJ/mol) |
| `coverage_dep_rxn_orders` | `dict[str, float]` — coverage-order modifiers μ from `$` lines / `add_coverage_dependency` |
| `parent` | owning `SurfaceMechanism` |

`kinetics` depends on `reaction_type`:

- **Arrhenius:** `A`, `beta`, `Ea`
- **Stick:** `S0`, `beta`, `Ea`

```python
rxn.stoichiometry
rxn.reaction_type
rxn.kinetics
rxn.coverage_dep_rxn_orders

rxn.reactants()   # subset of stoichiometry with coeff < 0
rxn.products()    # subset with coeff > 0
rxn.get_equation()  # fixed-width DETCHEM equation string
```

### Kinetics helpers

```python
rxn.get_arrhenius_kinetics()       # always {A, beta, Ea}; converts Stick via kinetic theory
rxn.calculate_arrhenius_from_stick()  # Stick only — returns Arrhenius params without mutating
rxn.change_to_arrhenius()          # Stick → Arrhenius in place
```

### Reaction thermo and activation quantities

Thermo uses the parent [`SpeciesDatabase`](species_database.md) and the entry’s stoichiometry (`T` in K; energies in J/mol):

```python
rxn.get_reaction_enthalpy(T=298.15)       # ΔH_r, J/mol
rxn.get_reaction_entropy(T=298.15)        # ΔS_r, J/(mol·K)
rxn.get_reaction_gibbs_energy(T=298.15)   # ΔG_r, J/mol

rxn.get_activation_enthalpy()             # ≈ Ea from Arrhenius form, J/mol
rxn.get_activation_entropy(T=298.15)      # J/(mol·K); TST-based, lightly tested
rxn.get_activation_gibbs_energy(T=298.15) # J/mol
```

### Coverage dependencies and reverse Arrhenius

```python
# μ on this reaction; ε is stored on the species (coverage-dependent ΔH_f)
rxn.add_coverage_dependency("O-Ni", epsilon=10_000.0, mu=0.0)  # ε in J/mol

# Call on the *reverse* entry — looks up the paired forward by negated stoichiometry
reverse_rxn.recompute_arrhenius_via_regression()
```

`recompute_arrhenius_via_regression` fits reverse Arrhenius parameters over a temperature window from the forward kinetics and current thermo. See [Edit thermo and restore reverse kinetics](#edit-thermo-and-restore-reverse-kinetics) for a full workflow.

## Use with drivers

Always pass the mechanism’s `SpeciesDatabase`. Pass the surface as a bare mechanism or as a name→mechanism dict:

```python
spec_db = mech.species_database

# Surfprobe / Batch often accept the bare mechanism (dict key = surface site name)
# Surfprobe(..., species_database=spec_db, surface=mech)

# Channel typically wants a dict keyed by catalog surface name
# Channel(..., species_database=spec_db, surface=mech.as_surface_dict())
```

See [Surfprobe](../guides/surfprobe.md) and [Channel](../guides/channel.md) for full setups, and [Running Simulations](running_simulations.md) for `.run()` / results.

## Write mechanism

Round-trip the kinetics to legacy Chemkin-style text (same format restriction as construction):

```python
mech.write_mechanism_legacy()  # str
```

## Edit thermo and restore reverse kinetics

After changing formation enthalpies or forward activation energies, reverse Arrhenius parameters must be recomputed so the mechanism stays thermodynamically consistent. Call `recompute_arrhenius_via_regression` **on each reverse** reaction (it looks up the paired forward by negated stoichiometry).

`separate_fwd_and_rev_reactions()` splits pairs; the first-seen direction in `mech.reactions` is treated as forward. You can also pair with `get_reverse_reaction(fwd)`.

```python
from copy import deepcopy
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

mech = deepcopy(SurfaceMechanism.load("CO_Methanation_over_Ni"))

fwd_reactions, rev_reactions = mech.separate_fwd_and_rev_reactions()

# Absolute formation enthalpy of a surface species (J/mol via NASA a6).
# Do not use coverage_dep_hf — that is coverage-dependent ε only.
sp = mech.species_database.get_species("H-Ni")
T_ref = 298.15
sp.update_hf(sp.get_hf(T_ref) + 10_000.0, T_ref)  # +10 kJ/mol

# Activation energy on a forward reaction (kinetics["Ea"] is J/mol)
fwd = mech.get_reaction_from_equation("Ni + CO2-Ni > O-Ni + CO-Ni")
fwd.kinetics["Ea"] = 120_000.0  # 120 kJ/mol

for rev in rev_reactions:
    rev.recompute_arrhenius_via_regression()
```

## Related

- [SpeciesDatabase](species_database.md) — thermochemistry used by the mechanism
- [Packaged Mechanisms](../utils/packaged_mechanisms.md) — catalog IDs and publications
- [Running Simulations](running_simulations.md) — `.run()`, results, and caching
- [Surfprobe guide](../guides/surfprobe.md) — end-to-end example with `surface=mech`
- [Energy Diagram](../utils/energy_diagram.md) — plotting barriers after mechanism edits
