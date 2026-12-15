# Energy diagrams

Technical API reference for energy-diagram helpers.

## Overview

`energy_diagram` plots reaction-path energy levels from a `SpeciesDatabase` and `SurfaceMechanism` (species states and transition-state barriers). This page is the technical contract; usage and figures live under the Utils guide.

## Public API

Import from `detchem.utils.EnergyDiagram`:

| Symbol | Role |
| --- | --- |
| `energy_diagram` | Build a matplotlib `Figure` for the diagram |
| `SpeciesState` | Named stoichiometric inventory at one column |
| `TransitionState` | Named barrier linked to a DETCHEM reaction equation |

```python
from detchem.utils.EnergyDiagram import (
    energy_diagram,
    SpeciesState,
    TransitionState,
)
```

Module default: `DEFAULT_TEMPERATURE = 298.15` (K).

Mutual exclusions: single-mechanism mode (`spec_db` + `mech_db`) **or** `mechanisms` list — not both. Multiple `coverages` cannot be combined with multiple `mechanisms`. Connections must go from an earlier column to a later column; state names must be unique.

## Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `columns` | `list[list[SpeciesState\|TransitionState]]` | *(required)* | Columns of states sharing an x position. |
| `connections` | `list[tuple[str, str]]` | *(required)* | Edges `(from_name, to_name)` between named states. |
| `spec_db` | `SpeciesDatabase \| None` | `None` | Species database (single-mechanism mode). |
| `mech_db` | `SurfaceMechanism \| None` | `None` | Surface mechanism (single-mechanism mode). |
| `T` | `float` | `298.15` | Temperature (K) for thermo / Gibbs. |
| `delta_H` | `bool` | `False` | `True` → plot ΔH°; else chemical potential / Gibbs. |
| `normalize_to` | `str \| None` | first state in column 0 | State name shifted to zero (θ=0 energy of first mechanism). |
| `unit` | `"kJ/mol" \| "eV"` | `"kJ/mol"` | Display energy unit. |
| `coverages` | `list[dict[str, float]] \| None` | `None` | Coverage overlays (single-mechanism); empty/`None` → one θ=0 overlay. |
| `title` | `str \| None` | `None` | Figure title. |
| `show_energy_labels` | `bool` | `True` | Annotate energy values on the plot. |
| `mechanisms` | `list[MechanismEntry] \| None` | `None` | Multi-mechanism overlays: `(spec_db, mech)` or `(spec_db, mech, label)`. |
| `columns[][].name` | `str` | *(required)* | Unique state name (used by `connections` / `normalize_to`). |
| `SpeciesState.species` | `dict[str, float\|int]` | *(required)* | Stoichiometric inventory for that state. |
| `TransitionState.label` | `str` | *(required)* | Display label for the barrier. |
| `TransitionState.transitionState` | `str` | *(required)* | DETCHEM reaction equation used for barrier lookup. |
| `connections[].0` | `str` | *(required)* | Source state name. |
| `connections[].1` | `str` | *(required)* | Target state name. |
| `coverages[][species]` | `float` | — | Coverage θ of `species` in that overlay. |
| `mechanisms[].0` | `SpeciesDatabase` | *(required)* | Species database for that overlay. |
| `mechanisms[].1` | `SurfaceMechanism` | *(required)* | Mechanism for that overlay. |
| `mechanisms[].2` | `str` | optional | Legend label for the overlay. |

Species-state energies include coverage-dependent enthalpy contributions when `coverages` are set; transition-state barriers use θ=0 activation enthalpy or Gibbs energy from the mechanism.

## Running

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.utils.EnergyDiagram import energy_diagram, SpeciesState, TransitionState

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

fig = energy_diagram(
    columns=[
        [SpeciesState("gas", {"CO": 1, "H2": 3})],
        [TransitionState("ads", "ads", "CO + Ni(s) > CO(s)")],
        [SpeciesState("adsorbed", {"CO(s)": 1, "H2": 3})],
    ],
    connections=[("gas", "ads"), ("ads", "adsorbed")],
    spec_db=spec_db,
    mech_db=mech,
    T=500.0,
    unit="kJ/mol",
)
```

## Related

- [Energy diagrams](../utils/energy_diagram.md) — usage guide and figures
- [SurfaceMechanism](surface_mechanism.md)
- [SpeciesDatabase](species_database.md)
