# Batch

Detailed documentation for the **Batch** driver (DETCHEM$^{\text{BATCH}}$).

## Overview

Batch runs a homogeneous (and optionally surface-coupled) batch reactor via the bundled DETCHEM binary. Configure the case with typed parameter dicts, then call `.run()`.

## Public API

Import from `detchem.batch`:

| Symbol | Role |
| --- | --- |
| `Batch` | Driver class |
| `BatchParameters` | Top-level input parameters |
| `BatchConstQuantity` / `BatchConstQuantityToken` | Constant quantity constraint |
| `BatchProfilePoint` | Profile / trajectory points |
| `BatchOutput` / `BatchOutputParams` | Output file / content options |
| `BatchSensitivity` | Sensitivity options |
| `BatchResult` | Structured run result |

```python
from detchem.batch import (
    Batch,
    BatchParameters,
    BatchResult,
)
```

## Construction

`Batch` requires `parameters` and `species_database`. Attach an optional `surface` (`SurfaceMechanism`) for surface-coupled runs.

```python
driver = Batch(
    parameters=BatchParameters(...),
    species_database=spec_db,
    surface=mech,  # optional
)
```

## Parameters

Mutual exclusions: `P_PROFILE` **or** `V_PROFILE` (not both); with `P_PROFILE` set initial `V/m3`, with `V_PROFILE` set initial `p/Pa`. Temperature: `T_PROFILE` **or** `CONST_QUANTITY`. Composition: `MOLEFRAC` **or** `MASSFRAC`.

Defaults: omitting `OUTPUT` injects all quantity flags on (`ensure_default_batch_output`; `fileNr` fixed at 1, not user-settable). With a surface mechanism attached, omitting `surface_model` injects `Fcatgeo=1.0` and `chemsurf.time=1.0`. Other omitted keys → DETCHEM defaults.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `time` | `float` | *(required)* | Integration end time (s). |
| `solver_id` | `int` | omit → DETCHEM | ODE/DAE solver selection. |
| `p/Pa` | `float` | omit → DETCHEM | Initial pressure (Pa); use with `V_PROFILE`. |
| `V/m3` | `float` | omit → DETCHEM | Initial volume (m³); use with `P_PROFILE`. |
| `A/m2` | `float` | omit → DETCHEM | Catalytic / geometric area (m²). |
| `ini_surf` | `bool` | omit → DETCHEM | Initialize surface state before integration. |
| `cov_relax` | `float` | omit → DETCHEM | Coverage relaxation factor. |
| `atol` | `float` | omit → DETCHEM | Absolute solver tolerance. |
| `rtol` | `float` | omit → DETCHEM | Relative solver tolerance. |
| `h` | `float` | omit → DETCHEM | Initial integration step. |
| `hmax` | `float` | omit → DETCHEM | Maximum integration step. |
| `daesol_ESW` | `float` | omit → DETCHEM | DAESOL ESW parameter. |
| `daesol_ETA` | `float` | omit → DETCHEM | DAESOL ETA parameter. |
| `MOLEFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Initial gas mole fractions (`*` allowed). |
| `MASSFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Initial gas mass fractions (`*` allowed). |
| `COVERAGE` | `dict[str, float\|str]` | omit → DETCHEM | Initial surface coverages (`*` allowed). |
| `V_PROFILE` | `list[[t, V]]` | — | Volume vs time profile points. |
| `P_PROFILE` | `list[[t, p]]` | — | Pressure vs time profile points. |
| `T_PROFILE` | `list[[t, T]]` | — | Temperature vs time profile points. |
| `CONST_QUANTITY.T/K` | `float` | *(required if block set)* | Temperature (K) for constant-quantity mode. |
| `CONST_QUANTITY.const_quantity` | `"H" \| "Q"` | omit → DETCHEM | Held quantity (enthalpy or heat). |
| `CONST_QUANTITY.surf_thermdata` | `bool` | omit → DETCHEM | Include surface thermodata in the balance. |
| `OUTPUT.mole` | `bool` | `true` (if `OUTPUT` injected) | Write mole amounts (`batch_n_001.plt`). |
| `OUTPUT.concentration` | `bool` | `true` (if injected) | Write concentrations (`batch_c_001.plt`). |
| `OUTPUT.mole_fraction` | `bool` | `true` (if injected) | Write mole fractions (`batch_x_001.plt`). |
| `OUTPUT.mass_fraction` | `bool` | `true` (if injected) | Write mass fractions (`batch_y_001.plt`). |
| `OUTPUT.dt_out` | `float` | omit → every step | Output interval (s). |
| `OUTPUT.monitor` | `int` | omit → DETCHEM | Screen / monitor frequency. |
| `SENSITIVITY.complete` | `bool` | omit → DETCHEM | Full sensitivity analysis. |
| `SENSITIVITY.absolute_sensitivity` | `bool` | omit → DETCHEM | Absolute sensitivities. |
| `SENSITIVITY.relative_sensitivity` | `bool` | omit → DETCHEM | Relative sensitivities. |
| `SENSITIVITY.d(n_i)/d(lnp_j)` | `bool` | omit → DETCHEM | Semi-normalized sensitivity. |
| `SENSITIVITY.threshold_lnp` | `float` | omit → DETCHEM | Threshold for `ln p` sensitivities. |
| `surface_model.Fcatgeo` | `float \| str` | `1.0` (if injected) | Catalytic / geometric area factor. |
| `surface_model.chemsurf.time` | `float \| str` | `1.0` (if injected) | CHEMSURF integration time. |
| `surface_model.chemsurf.hini` | `float \| str` | omit → DETCHEM | CHEMSURF initial step. |
| `surface_model.chemsurf.aTol` | `float \| str` | omit → DETCHEM | CHEMSURF absolute tolerance. |
| `surface_model.chemsurf.rTol` | `float \| str` | omit → DETCHEM | CHEMSURF relative tolerance. |
| `surface_model.chemsurf.maxIter` | `float \| str \| int` | omit → DETCHEM | CHEMSURF max iterations. |
| `surface_model.chemsurf.analytical` | `bool \| str` | omit → DETCHEM | Analytical Jacobian / rates. |
| `surface_model.chemsurf.write_file` | `bool \| str` | omit → DETCHEM | Write CHEMSURF debug file. |
| `surface_model.eff_model` | `str \| object` | omit → DETCHEM | `"NO"` or species list for effective diffusivity. |
| `surface_model.eff_model.species` | `list[str]` | *(required if object)* | Species for `<EFF_MODEL>`. |
| `surface_model.eff_model.threshold` | `float` | omit → DETCHEM | Effective-model threshold. |
| `surface_model.mixed_diff.porosity` | `float \| str` | omit → DETCHEM | Washcoat porosity (`MIXED_DIFF`). |
| `surface_model.mixed_diff.tau` | `float \| str` | omit → DETCHEM | Tortuosity. |
| `surface_model.mixed_diff.diameter` | `float \| str` | omit → DETCHEM | Pore diameter. |
| `surface_model.mixed_diff.zone.ngrid` | `int` | omit → DETCHEM | Washcoat grid points. |
| `surface_model.mixed_diff.zone.aspect` | `float \| str` | omit → DETCHEM | Zone aspect ratio. |
| `surface_model.mixed_diff.zone.thickness` | `float \| str` | omit → DETCHEM | Washcoat thickness. |
| `surface_model.mixed_diff.solver.time` | `float \| str` | omit → DETCHEM | Diffusion solver time. |
| `surface_model.mixed_diff.solver.hini` | `float \| str` | omit → DETCHEM | Diffusion solver initial step. |
| `surface_model.mixed_diff.solver.rtol` | `float \| str` | omit → DETCHEM | Diffusion relative tolerance. |
| `surface_model.mixed_diff.solver.atol` | `float \| str` | omit → DETCHEM | Diffusion absolute tolerance. |
| `surface_model.molecular_diff.porosity` | `float \| str` | omit → DETCHEM | Molecular-diffusion porosity. |
| `surface_model.molecular_diff.tau` | `float \| str` | omit → DETCHEM | Tortuosity. |
| `surface_model.molecular_diff.diameter` | `float \| str` | omit → DETCHEM | Pore diameter. |
| `surface_model.molecular_diff.zone.ngrid` | `int` | omit → DETCHEM | Grid points. |
| `surface_model.molecular_diff.zone.aspect` | `float \| str` | omit → DETCHEM | Aspect ratio. |
| `surface_model.molecular_diff.zone.thickness` | `float \| str` | omit → DETCHEM | Thickness. |
| `surface_model.molecular_diff.solver.time` | `float \| str` | omit → DETCHEM | Solver time. |
| `surface_model.molecular_diff.solver.hini` | `float \| str` | omit → DETCHEM | Initial step. |
| `surface_model.molecular_diff.solver.rtol` | `float \| str` | omit → DETCHEM | Relative tolerance. |
| `surface_model.molecular_diff.solver.atol` | `float \| str` | omit → DETCHEM | Absolute tolerance. |
| `surface_model.knudsen_diff.porosity` | `float \| str` | omit → DETCHEM | Knudsen-diffusion porosity. |
| `surface_model.knudsen_diff.tau` | `float \| str` | omit → DETCHEM | Tortuosity. |
| `surface_model.knudsen_diff.diameter` | `float \| str` | omit → DETCHEM | Pore diameter. |
| `surface_model.knudsen_diff.zone.ngrid` | `int` | omit → DETCHEM | Grid points. |
| `surface_model.knudsen_diff.zone.aspect` | `float \| str` | omit → DETCHEM | Aspect ratio. |
| `surface_model.knudsen_diff.zone.thickness` | `float \| str` | omit → DETCHEM | Thickness. |
| `surface_model.knudsen_diff.solver.time` | `float \| str` | omit → DETCHEM | Solver time. |
| `surface_model.knudsen_diff.solver.hini` | `float \| str` | omit → DETCHEM | Initial step. |
| `surface_model.knudsen_diff.solver.rtol` | `float \| str` | omit → DETCHEM | Relative tolerance. |
| `surface_model.knudsen_diff.solver.atol` | `float \| str` | omit → DETCHEM | Absolute tolerance. |
| `surface_model.random_pore.zone.thickness` | `float` | *(required if block set)* | Random-pore zone thickness. |
| `surface_model.random_pore.zone.ngrid` | `int` | *(required if block set)* | Random-pore grid points. |
| `surface_model.random_pore.macro.porosity` | `float` | *(required if block set)* | Macro-pore porosity. |
| `surface_model.random_pore.macro.diameter` | `float` | *(required if block set)* | Macro-pore diameter. |
| `surface_model.random_pore.micro.porosity` | `float` | *(required if block set)* | Micro-pore porosity. |
| `surface_model.random_pore.micro.diameter` | `float` | *(required if block set)* | Micro-pore diameter. |
| `surface_model.random_pore.solver.time` | `float` | omit → DETCHEM | Random-pore solver time. |

At most one of `mixed_diff`, `random_pore`, `molecular_diff`, `knudsen_diff`. See the [Batch guide](../guides/batch.md) for a worked example.

## Running

```python
result: BatchResult = driver.run()
```

## Results and outputs

On success, `result.output` exposes:

| Property | File | Default |
| --- | --- | --- |
| `moles` | `batch_n_001.plt` | on |
| `concentrations` | `batch_c_001.plt` | on |
| `mole_fractions` | `batch_x_001.plt` | on |
| `mass_fractions` | `batch_y_001.plt` | on |
| `conversions` | *(derived from `moles` + `mole_fractions`)* | — |

Omitting `OUTPUT` enables all four quantity files. Override individual flags via `BatchOutputParams` if needed. `dt_out` is optional (omit → every integration step). File number is fixed at `001` and is not user-configurable.

`conversions` is a post-processed property: \(1 - n(t)/n(t_0)\) from `moles`, restricted to gas-phase species listed as `x*` in `mole_fractions` (surface `cov*` excluded). Result columns use bare gas names (e.g. `CO`). It is not a DETCHEM output file.

Mole- and mass-fraction tables also include surface coverages as `cov*` columns when surface chemistry is active.

## Related

- [Batch guide](../guides/batch.md)
- Examples under `examples/batch/` in the repository
