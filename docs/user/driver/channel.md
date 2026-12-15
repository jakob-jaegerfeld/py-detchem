# Channel

Detailed documentation for the **Channel** driver (DETCHEM$^{\text{CHANNEL}}$).

## Overview

Channel simulates flow and chemistry in a catalytic channel (sections, wall, inlet, optional washcoat / mixed diffusion). Configure the case with typed parameter dicts, then call `.run()`.

## Public API

Import from `detchem.channel`:

| Symbol | Role |
| --- | --- |
| `Channel` | Driver class |
| `ChannelParameters` | Top-level input parameters |
| `ChannelBasics` | Core channel setup |
| `ChannelInlet` / `InletParameters` | Inlet conditions |
| `ChannelWall` | Wall / thermal boundary |
| `ChannelSection` | Axial sections |
| `ChannelSolver` / `ChannelTolerance` | Numerics |
| `ChannelTProfile` | Temperature profile |
| `MixedDiffParams` / `MixedDiffSolver` / `MixedDiffZone` | Mixed diffusion |
| `SurfaceModelParameters` | Surface / washcoat model |
| `ChannelOutput` / `ChannelOutputParams` | Output options |
| `ChannelResult` | Structured run result |

```python
from detchem.channel import (
    Channel,
    ChannelParameters,
    ChannelResult,
)
```

## Construction

`Channel` requires `parameters` and `species_database`. Attach surface / gas mechanisms as needed for the case.

```python
driver = Channel(
    parameters=ChannelParameters(...),
    species_database=spec_db,
    # surface / mechanisms as required
)
```

## Parameters

Mutual exclusions: `inlet.molefracs` **or** `inlet.massfracs`. For `tprofile`, provide at most one of `discrete`, `linear`, or `isotherm`. At most one of `surface_model.mixed_diff`, `random_pore`, `molecular_diff`, `knudsen_diff`.

Defaults: omitting `solver` / `output` injects example-aligned values (`hini=1e-10`, `hmax=0.01`; `outg`/`outs`/`outflux`/`summary`/`molefrac` true, `file=1`, `monitor=1`). With a surface mechanism, omitting `surface_model` injects `Fcatgeo=1.0` and `chemsurf.time=1.0`. Other omitted keys → DETCHEM defaults. Many numeric fields accept unit-bearing strings (e.g. `5[cm]`).

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `Version` | `str` | omit → DETCHEM | Optional DETCHEMCHANNEL version tag. |
| `basics.ngrid` | `int` | *(required)* | Number of axial grid points. |
| `basics.zmax` | `float \| str` | *(required)* | Channel length (axial end). |
| `basics.rmax` | `float \| str` | *(required)* | Channel radius / half-height. |
| `basics.title` | `str` | omit → DETCHEM | Case title. |
| `basics.planar` | `bool` | omit → DETCHEM | Planar channel geometry. |
| `basics.zmin` | `float \| str` | omit → DETCHEM | Axial start coordinate. |
| `basics.rmin` | `float \| str` | omit → DETCHEM | Inner radial bound. |
| `inlet.T0` | `float \| str` | *(required)* | Inlet temperature. |
| `inlet.u0` | `float \| str` | *(required)* | Inlet velocity. |
| `inlet.p` | `float \| str` | omit → DETCHEM | Inlet pressure. |
| `inlet.molefracs` | `dict[str, float\|str]` | omit → DETCHEM | Inlet mole fractions (`*` allowed). |
| `inlet.massfracs` | `dict[str, float\|str]` | omit → DETCHEM | Inlet mass fractions (`*` allowed). |
| `sections[].to` | `float \| str` | omit → DETCHEM | Axial end of this section. |
| `sections[].gaschem` | `bool` | omit → DETCHEM | Enable gas-phase chemistry in the section. |
| `sections[].wall.boundary` | `bool` | omit → DETCHEM | Treat wall as a boundary. |
| `sections[].wall.surfchem` | `bool` | omit → DETCHEM | Enable surface chemistry on the wall. |
| `sections[].wall.adiabatic` | `bool` | omit → DETCHEM | Adiabatic wall. |
| `sections[].wall.Fcatgeo` | `float \| str` | omit → DETCHEM | Catalytic / geometric area factor on the wall. |
| `sections[].wall.mechanism` | `str` | omit → DETCHEM | Mechanism name for the wall. |
| `sections[].inwall.boundary` | `bool` | omit → DETCHEM | Treat inner wall as a boundary. |
| `sections[].inwall.surfchem` | `bool` | omit → DETCHEM | Surface chemistry on the inner wall. |
| `sections[].inwall.adiabatic` | `bool` | omit → DETCHEM | Adiabatic inner wall. |
| `sections[].inwall.Fcatgeo` | `float \| str` | omit → DETCHEM | Inner-wall catalytic / geometric factor. |
| `sections[].inwall.mechanism` | `str` | omit → DETCHEM | Mechanism name for the inner wall. |
| `solver.hini` | `float \| str` | `1e-10` (if injected) | Initial solver step. |
| `solver.hmin` | `float \| str` | omit → DETCHEM | Minimum solver step. |
| `solver.hmax` | `float \| str` | `0.01` (if injected) | Maximum solver step. |
| `solver.chemmax` | `int` | omit → DETCHEM | Chemistry sub-step limit. |
| `solver.p_relax` | `float \| str` | omit → DETCHEM | Pressure relaxation factor. |
| `solver.bulk` | `str` | omit → DETCHEM | Bulk / continuum solver option. |
| `tolerance.mdot.atol` | `float` | omit → DETCHEM | Absolute tolerance for mass-flow residual. |
| `tolerance.mdot.rtol` | `float` | omit → DETCHEM | Relative tolerance for mass-flow residual. |
| `tolerance.pdot.atol` | `float` | omit → DETCHEM | Absolute tolerance for pressure residual. |
| `tolerance.pdot.rtol` | `float` | omit → DETCHEM | Relative tolerance for pressure residual. |
| `tolerance.hdot.atol` | `float` | omit → DETCHEM | Absolute tolerance for enthalpy residual. |
| `tolerance.hdot.rtol` | `float` | omit → DETCHEM | Relative tolerance for enthalpy residual. |
| `tolerance.radius.atol` | `float` | omit → DETCHEM | Absolute tolerance for radius residual. |
| `tolerance.radius.rtol` | `float` | omit → DETCHEM | Relative tolerance for radius residual. |
| `tolerance.temperature.atol` | `float` | omit → DETCHEM | Absolute tolerance for temperature residual. |
| `tolerance.temperature.rtol` | `float` | omit → DETCHEM | Relative tolerance for temperature residual. |
| `output.outg` | `bool` | `true` (if injected) | Write gas-phase profiles. |
| `output.outs` | `bool` | `true` (if injected) | Write surface profiles. |
| `output.outflux` | `bool` | `true` (if injected) | Write flux profiles. |
| `output.Sherwood` | `bool` | omit → DETCHEM | Write Sherwood-number output. |
| `output.summary` | `bool` | `true` (if injected) | Write summary output. |
| `output.file` | `int` | `1` (if injected) | Output file number. |
| `output.copy` | `bool` | omit → DETCHEM | Copy outputs / duplicate files. |
| `output.minstep` | `float \| str` | omit → DETCHEM | Minimum output step. |
| `output.monitor` | `int` | `1` (if injected) | Screen / monitor frequency. |
| `output.molefrac` | `bool` | `true` (if injected) | Write mole-fraction profiles. |
| `output.paraviewOut` | `bool` | omit → DETCHEM | Write ParaView output. |
| `tprofile.ignite_at` | `float` | omit → DETCHEM | Ignition axial location. |
| `tprofile.ignore_below` | `float` | omit → DETCHEM | Ignore profile below this coordinate. |
| `tprofile.adiabatic` | `bool` | omit → DETCHEM | Adiabatic temperature-profile mode. |
| `tprofile.discrete` | `list[[z, T]]` | — | Discrete wall / channel temperature points. |
| `tprofile.linear` | `list[[z, T]]` | — | Linear temperature-profile segments. |
| `tprofile.isotherm` | `list[float]` | — | Isothermal temperature values. |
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

See the [Channel guide](../guides/channel.md) for a worked example.

## Running

```python
result: ChannelResult = driver.run()
```

## Results and outputs

Describe `ChannelResult` fields and which DETCHEM output files are written when enabled.

## Related

- [Channel guide](../guides/channel.md)
- Examples under `examples/channel/` in the repository
