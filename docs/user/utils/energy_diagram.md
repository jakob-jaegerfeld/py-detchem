# Energy diagrams

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`energy_diagram.ipynb`](../notebooks/energy_diagram.ipynb)

!!! warning
    Use a **thermodynamically consistent** mechanism. Species-state energies come from
    thermochemistry alone, while each transition state is placed at
    *reactant energy + forward barrier* from the kinetics. Consistency between
    forward/reverse barriers and the thermochemical ΔH / ΔG of the step is what makes
    that TS line up sensibly with both the reactant and the product state on the
    diagram. If unsure, whether your mechanism is thermodynamically consistent, call `is_mechanism_thermodynamically_consistent()` on your [SurfaceMechanism](../basics/surface_mechanism.md) instance.

Plot a reaction energy diagram (enthalpy or Gibbs energy) from a
[`SpeciesDatabase`](../basics/species_database.md) and a
[`SurfaceMechanism`](../basics/surface_mechanism.md).

You define named states left → right, connect them, and call `energy_diagram`.
The examples below use the packaged [`CO_Methanation_over_Ni`](packaged_mechanisms.md) mechanism.

## Quick start

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.utils.EnergyDiagram import (
    energy_diagram,
    SpeciesState,
    TransitionState,
)

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

CO_DISS = "Ni + CO-Ni > O-Ni + C-Ni"
C_H = "H-Ni + C-Ni > Ni + CH-Ni"
CH_H = "CH-Ni + H-Ni > CH2-Ni + Ni"
CH2_H = "CH2-Ni + H-Ni > CH3-Ni + Ni"
CH3_H = "CH3-Ni + H-Ni > Ni + CH4-Ni"

columns = [
    [SpeciesState("1", {"CO": 1, "H2": 2})],
    [SpeciesState("2", {"CO-Ni": 1, "H2": 2})],
    [SpeciesState("3", {"CO-Ni": 1, "H-Ni": 4})],
    [TransitionState("TS_diss", "", CO_DISS)],
    [SpeciesState("4", {"O-Ni": 1, "C-Ni": 1, "H-Ni": 4})],
    [TransitionState("TS_CH", "", C_H)],
    [SpeciesState("5", {"O-Ni": 1, "CH-Ni": 1, "H-Ni": 3})],
    [TransitionState("TS_CH2", "", CH_H)],
    [SpeciesState("6", {"O-Ni": 1, "CH2-Ni": 1, "H-Ni": 2})],
    [TransitionState("TS_CH3", "", CH2_H)],
    [SpeciesState("7", {"O-Ni": 1, "CH3-Ni": 1, "H-Ni": 1})],
    [TransitionState("TS_CH4", "", CH3_H)],
    [SpeciesState("8", {"O-Ni": 1, "CH4-Ni": 1})],
    [SpeciesState("9", {"O-Ni": 1, "CH4": 1})],
]

connections = [
    ("1", "2"),
    ("2", "3"),
    ("3", "TS_diss"),
    ("TS_diss", "4"),
    ("4", "TS_CH"),
    ("TS_CH", "5"),
    ("5", "TS_CH2"),
    ("TS_CH2", "6"),
    ("6", "TS_CH3"),
    ("TS_CH3", "7"),
    ("7", "TS_CH4"),
    ("TS_CH4", "8"),
    ("8", "9"),
]

fig = energy_diagram(
    columns=columns,
    connections=connections,
    spec_db=spec_db,
    mech_db=mech,
    T=298.15,
    delta_H=True,   # True → ΔH°; False → Gibbs
    unit="eV",      # or "kJ/mol"
    title="CO methanation over Ni",
    show_energy_labels=False,
)
```

That’s the whole workflow: load data → list states → connect them → plot.

![CO methanation energy path over Ni](../assets/utils/energy_diagram/co_methanation_path.png){ width="90%" }

## States

Two kinds of state:

- **`SpeciesState(name, species)`** — a bar at the stoichiometric sum of species energies.
- **`TransitionState(name, label, transitionState)`** — a shorter bar at *reactant + barrier*.
  Pass the reaction equation as species separated by `+` / `>` (fixed-width DETCHEM
  spacing is optional), or use `rxn.get_equation()`.

`columns` is left → right. Each column is a list of states that share an x-position
(usually one state; several when paths run in parallel).

`connections` is a list of `(from_name, to_name)` pairs. Adsorption / desorption without
an explicit TS is just two `SpeciesState` columns connected directly.

Useful options on `energy_diagram`:

| Argument | Meaning |
| --- | --- |
| `T` | Temperature in K (default 298.15) |
| `delta_H` | `True` → enthalpies; `False` → Gibbs energies |
| `unit` | `"eV"` or `"kJ/mol"` |
| `normalize_to` | State name shifted to zero (default: first state) |
| `show_energy_labels` | Numeric values on bars |
| `title` | Optional figure title |

The return value is a matplotlib `Figure` — tweak with `fig.gca()` before saving.

---

## Going further

The sections below cover overlays, branching paths, and multi-mechanism comparisons.
Skip them until you need them.

### Coverage overlays

Pass several coverage dictionaries. The first is drawn solid; later ones are dashed.
Species states pick up coverage-dependent energies; TS bars stay at the θ = 0 barrier.

```python
fig_cov = energy_diagram(
    columns=columns,
    connections=connections,
    spec_db=spec_db,
    mech_db=mech,
    T=298.15,
    delta_H=True,
    unit="eV",
    coverages=[
        {"Ni": 1},       # solid — zero coverage limit
        {"C-Ni": 1.0},   # dashed overlay
    ],
    title="CO methanation — coverage overlay",
    show_energy_labels=False,
)
```

![CO methanation coverage overlay](../assets/utils/energy_diagram/co_methanation_coverage.png){ width="90%" }

### Parallel / branching paths

Put several states in the same column and connect both branches. Example: CO activation
via direct dissociation, H-assisted dissociation, and the formyl intermediate.

```python
CO_H_ASSIST = "CO-Ni + H-Ni > OH-Ni + C-Ni"
CO_HCO = "CO-Ni + H-Ni > HCO-Ni + Ni"
HCO_DISS = "HCO-Ni + Ni > O-Ni + CH-Ni"

columns_branch = [
    [SpeciesState("A", {"CO-Ni": 1, "H-Ni": 1})],
    [
        TransitionState("TS_direct", "direct", CO_DISS),
        TransitionState("TS_hass", "H-assist", CO_H_ASSIST),
        TransitionState("TS_hco", "formyl", CO_HCO),
    ],
    [
        SpeciesState("B_direct", {"O-Ni": 1, "C-Ni": 1, "H-Ni": 1}),
        SpeciesState("B_hass", {"OH-Ni": 1, "C-Ni": 1}),
        SpeciesState("B_hco", {"HCO-Ni": 1}),
    ],
    [TransitionState("TS_hco2", "", HCO_DISS)],
    [SpeciesState("C_hco", {"O-Ni": 1, "CH-Ni": 1})],
]

connections_branch = [
    ("A", "TS_direct"),
    ("A", "TS_hass"),
    ("A", "TS_hco"),
    ("TS_direct", "B_direct"),
    ("TS_hass", "B_hass"),
    ("TS_hco", "B_hco"),
    ("B_hco", "TS_hco2"),
    ("TS_hco2", "C_hco"),
]

fig_branch = energy_diagram(
    columns=columns_branch,
    connections=connections_branch,
    spec_db=spec_db,
    mech_db=mech,
    T=298.15,
    delta_H=True,
    unit="eV",
    title="CO activation branches",
    show_energy_labels=False,
)
```

![CO activation branching paths](../assets/utils/energy_diagram/co_activation_branching.png){ width="70%" }

Connections must go from an earlier column to a later one. Each TS needs exactly one
incoming connection (its reactant state).

### Multi-mechanism overlays

Share the same `columns` / `connections`, and pass different
`(SpeciesDatabase, SurfaceMechanism, label)` tuples. Do **not** also pass
`spec_db` / `mech_db`, and do **not** combine multiple mechanisms with multiple
coverages in one call.

```python
from copy import deepcopy

spec_lit = deepcopy(spec_db)
mech_lit = deepcopy(mech)
# Adjust formation enthalpies / Ea on the copies for a literature comparison, then:

fig_multi = energy_diagram(
    columns=columns,
    connections=connections,
    mechanisms=[
        (spec_db, mech, "This work"),
        (spec_lit, mech_lit, "Literature"),
    ],
    T=298.15,
    unit="eV",
    delta_H=True,
    show_energy_labels=False,
)
```

### Tips

- Prefer thermodynamically consistent mechanisms so TS bars (reactant + barrier) agree with product-state thermochemistry.
- Use reaction equations that match mechanism stoichiometry (compact `A + B > C + D` is fine; or `rxn.get_equation()`).
- Neighboring species states should match the reaction’s reactants / products (excluding the bare site), or validation fails — often because the TS equation is written in the reverse direction of the path.
- Prefer short unique state names (`"1"`, `"TS2"`, …); they only appear in connections.
- Species labels on the figure are built automatically from the `species` inventory.
