# Surfprobe

Detailed documentation for the **Surfprobe** driver (DETCHEM$^{\text{SURFPROBE}}$).

## Overview

Surfprobe evaluates surface chemistry / probe scenarios (for example CHEMSURF and catalytic geometry) against a gas composition. Configure the case with typed parameter dicts, then call `.run()`.

## Public API

Import from `detchem.surfprobe`:

| Symbol | Role |
| --- | --- |
| `Surfprobe` | Driver class |
| `SurfprobeParameters` | Top-level input parameters |
| `SurfaceModelParameters` / `ChemsurfParams` | Surface model |
| `SurfprobeOutput` | Output options |
| `SurfprobeResult` | Structured run result |

```python
from detchem.surfprobe import (
    Surfprobe,
    SurfprobeParameters,
    SurfprobeResult,
)
```

## Construction

`Surfprobe` requires `parameters`, a species database, and a surface mechanism for the catalytic surface.

```python
driver = Surfprobe(
    parameters=SurfprobeParameters(...),
    species_database=spec_db,
    surface=mech,
)
```

## Parameters

Mutual exclusions: `molefracs` **or** `massfracs`. At most one washcoat diffusion block among `mixed_diff`, `random_pore`, `molecular_diff`, `knudsen_diff`.

With a surface mechanism attached, omitting `surface_model` injects `Fcatgeo=1.0` and `chemsurf.time=1.0`. Other omitted keys → DETCHEM defaults. `T` / `p` are rendered as DETCHEM `T/K` and `p/Pa`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `T` | `float \| str` | *(required)* | Gas temperature (K). |
| `p` | `float \| str` | *(required)* | Pressure (Pa). |
| `molefracs` | `dict[str, float\|str]` | omit → DETCHEM | Gas mole fractions (`*` allowed). |
| `massfracs` | `dict[str, float\|str]` | omit → DETCHEM | Gas mass fractions (`*` allowed). |
| `surface.initial` | `dict[str, float\|str]` | omit → DETCHEM | Initial surface coverages (`*` allowed). |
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
| `surface_model.mixed_diff.porosity` | `float \| str` | omit → DETCHEM | Washcoat porosity. |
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

See the [Surfprobe guide](../guides/surfprobe.md) for a worked example.

## Running

```python
result: SurfprobeResult = driver.run()
```

## Results and outputs

Describe `SurfprobeResult` fields and which DETCHEM output files are written when enabled.

## Related

- [Surfprobe guide](../guides/surfprobe.md)
- Examples under `examples/surfprobe/` in the repository
