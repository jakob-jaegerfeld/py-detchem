# CSTR

Detailed documentation for the **CSTR** driver (DETCHEM$^{\text{CSTR}}$).

## Overview

CSTR runs a continuous stirred tank reactor (homogeneous and optionally surface-coupled) via the bundled DETCHEM binary. Configure the case with typed parameter dicts, then call `.run()`. Optional `<CASCADE>` divides the reactor into tanks in series.

## Public API

Import from `detchem.cstr`:

| Symbol | Role |
| --- | --- |
| `Cstr` | Driver class |
| `CstrParameters` | Top-level input parameters |
| `CstrInitial` / `CstrInlet` | Initial and inlet blocks |
| `CstrCascadeParams` | Tank-in-series options |
| `CstrOutput` | Parsed output loaders |
| `CstrResult` | Structured run result |
| `SurfaceModelParameters` / `ChemsurfParams` | Shared surface-model types |

```python
from detchem.cstr import (
    Cstr,
    CstrParameters,
    CstrInitial,
    CstrInlet,
    CstrResult,
)
```

## Construction

`Cstr` requires `parameters` and `species_database`. Attach an optional `surface` (`SurfaceMechanism`) for surface-coupled runs.

```python
driver = Cstr(
    parameters=CstrParameters(...),
    species_database=spec_db,
    surface=mech,  # optional
)
```

## Parameters

Composition: provide `MOLEFRAC` **or** `MASSFRAC` under `INITIAL` / `INLET` (not both). Constant `volume` and UDF volume are mutually exclusive in practice (UDF volume is not rendered by the Python driver yet).

Defaults: `fileNr` is always forced to `1` at render (`ensure_default_cstr_params`). With a surface mechanism attached, omitting `surface_model` injects default CHEMSURF / `Fcatgeo`. Other omitted keys → DETCHEM defaults.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `INITIAL.T` | `float \| str` | *(required)* | Initial reactor temperature (K). |
| `INITIAL.MOLEFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Initial gas mole fractions (`*` allowed). |
| `INITIAL.MASSFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Initial gas mass fractions (`*` allowed). |
| `INITIAL.COVERAGE` | `dict[str, float\|str]` | omit → DETCHEM | Initial surface coverages (`*` allowed). |
| `INLET.T` | `float \| str` | *(required)* | Inlet temperature (K). |
| `INLET.Vflux` | `float \| str` | *(required)* | Inlet volume flux at current T, p (m³/s). |
| `INLET.MOLEFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Inlet gas mole fractions (`*` allowed). |
| `INLET.MASSFRAC` | `dict[str, float\|str]` | omit → DETCHEM | Inlet gas mass fractions (`*` allowed). |
| `time` | `float \| str` | *(required)* | Integration end time (s). |
| `p/Pa` | `float \| str` | omit → DETCHEM | Pressure (Pa). |
| `volume` | `float \| str` | omit → DETCHEM | Reactor volume (m³). |
| `surface` | `float \| str` | omit → DETCHEM | Catalytic surface area (m²). |
| `isothermal` | `bool` | omit → DETCHEM | `True` holds T; `False` solves enthalpy (adiabatic). |
| `dT/s` | `float \| str` | omit → DETCHEM | Linear T ramp for TPD (K/s). |
| `dT/min` | `float \| str` | omit → DETCHEM | Linear T ramp for TPD (K/min). |
| `cov_relax` | `float \| str` | omit → DETCHEM | Coverage under-relaxation factor. |
| `ini_surf` | `bool` | omit → DETCHEM | Call CHEMSURF for initial coverages before integration. |
| `thermal_coverage_contribution` | `bool` | omit → DETCHEM | Include surface species in the heat balance. |
| `fileNr` | `int` | `1` (forced) | Output file number; always rendered as `1`. |
| `dt_out` | `float \| str` | omit → every step | Minimum output interval (s). |
| `atol` | `float \| str` | omit → DETCHEM | Absolute concentration tolerance. |
| `rtol` | `float \| str` | omit → DETCHEM | Relative concentration tolerance. |
| `h` | `float \| str` | omit → DETCHEM | Initial integration step (s). |
| `CASCADE.nsect` | `int` | *(required if block set)* | Number of tanks in series. |
| `CASCADE.aspect` | `float` | omit → DETCHEM | Size factor between consecutive tanks (`1` = equal). |
| `CASCADE.reset_coverage` | `bool` | omit → DETCHEM | Restart each section with the same initial coverages. |
| `surface_model.Fcatgeo` | `float \| str` | `1.0` (if injected) | Catalytic / geometric area factor. |
| `surface_model.chemsurf.time` | `float \| str` | `1.0` (if injected) | CHEMSURF integration time. |
| `surface_model.chemsurf.hini` | `float \| str` | omit → DETCHEM | CHEMSURF initial step. |
| `surface_model.chemsurf.aTol` | `float \| str` | omit → DETCHEM | CHEMSURF absolute tolerance. |
| `surface_model.chemsurf.rTol` | `float \| str` | omit → DETCHEM | CHEMSURF relative tolerance. |
| `surface_model.chemsurf.maxIter` | `float \| str \| int` | omit → DETCHEM | CHEMSURF max iterations. |
| `surface_model.chemsurf.analytical` | `bool \| str` | omit → DETCHEM | Analytical Jacobian / rates. |
| `surface_model.chemsurf.write_file` | `bool \| str` | omit → DETCHEM | Write CHEMSURF debug file. |

See the [CSTR guide](../guides/cstr.md) for worked single-tank and cascade examples.

## Running

```python
result: CstrResult = driver.run()
```

## Results and outputs

On success, `result.output` exposes:

| Property / method | File | Notes |
| --- | --- | --- |
| `cstr` | `cstr001.plt` | Primary (or first cascade section) time series. |
| `section(k)` | `cstr{k:03d}.plt` | 1-based section / file index. |
| `sections` | `cstr*.plt` | All section PLTs discovered in the run directory. |
| `cascade` | `cascade.txt` | Present when `<CASCADE>` was used. |

`cstr***.plt` columns include `time`, `T`, mole fractions `X*`, mass fractions `Y*`, and (when surface chemistry is active) additional state / coverage columns as written by DETCHEM. File number is fixed at `001` for non-cascade runs. Cascade runs write one PLT per section (numbering starts at 1) plus `cascade.txt` with `num` and `relative position`.

## Related

- [CSTR guide](../guides/cstr.md)
- Examples under `examples/cstr/` in the repository
