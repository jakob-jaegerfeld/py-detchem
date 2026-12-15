# Equil

Detailed documentation for the **Equil** driver (DETCHEM$^{\text{EQUIL}}$).

## Overview

Equil computes chemical equilibrium (single point or temperature range), including optional condensed phases. Configure the case with typed parameter dicts, then call `.run()`.

## Public API

Import from `detchem.equil`:

| Symbol | Role |
| --- | --- |
| `Equil` | Driver class |
| `EquilParameters` | Top-level input parameters |
| `EquilConstToken` | Constant condition token (e.g. `p T`, `V T`) |
| `EquilTRange` | Temperature sweep |
| `EquilCondensed` | Condensed-phase options |
| `EquilOutput` | Output options |
| `EquilResult` | Structured run result |

```python
from detchem.equil import (
    Equil,
    EquilParameters,
    EquilResult,
)
```

## Construction

`Equil` requires `parameters` and a `SpeciesDatabase` (thermodynamics only; for example from a packaged `SurfaceMechanism.load(...)`).

```python
driver = Equil(
    parameters=EquilParameters(...),
    species_database=spec_db,
)
```

## Parameters

Mutual exclusions: `molefracs` **or** `massfracs`. `const` is exactly two of `{p, V, T, S, H}` (do not combine `T` and `H`). Temperature: one form of `T` only — scalar, list, or `{from, to, step}` range. Numeric fields may be unit-bearing strings (e.g. `1013.25[hPa]`). Omitted optionals → DETCHEM defaults.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `species` | `list[str]` | *(required)* | Species names included in the equilibrium calculation. |
| `const` | `list["p"\|"V"\|"T"\|"S"\|"H"]` | *(required)* | Exactly two held thermodynamic properties. |
| `T` | `float \| list \| range` | omit → DETCHEM | Temperature (K), list of temperatures, or sweep. |
| `T.from` | `float \| str` | *(required if range)* | Start of temperature sweep. |
| `T.to` | `float \| str` | *(required if range)* | End of temperature sweep. |
| `T.step` | `float \| str` | *(required if range)* | Step of temperature sweep. |
| `p` | `float \| str` | omit → DETCHEM | Pressure (held or consistent with `const`). |
| `V` | `float \| str` | omit → DETCHEM | Volume (held or consistent with `const`). |
| `atol` | `float \| str` | omit → DETCHEM | Absolute solver tolerance. |
| `rtol` | `float \| str` | omit → DETCHEM | Relative solver tolerance. |
| `Ttol` | `float \| str` | omit → DETCHEM | Temperature convergence tolerance. |
| `molefracs` | `dict[str, float\|str]` | omit → DETCHEM | Initial / feed mole fractions (`*` allowed). |
| `massfracs` | `dict[str, float\|str]` | omit → DETCHEM | Initial / feed mass fractions (`*` allowed). |
| `condensed[].species` | `str` | *(required if condensed)* | Condensed-phase species name. |
| `condensed[].density` | `float \| str` | *(required if condensed)* | Condensed density (kg/m³). |

See the [Equil guide](../guides/equil.md) for a full worked example.

## Running

```python
result: EquilResult = driver.run()
```

## Results and outputs

On success, `result.output.equil` loads `equil.plt` (thermodynamic state plus `n*` amounts and `X*` mole fractions for each temperature or the single point).

## Related

- [Equil guide](../guides/equil.md)
- Examples under `examples/equil/` in the repository
