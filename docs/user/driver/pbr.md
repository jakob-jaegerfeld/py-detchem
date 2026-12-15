# PBR

Detailed documentation for the **PBR** driver (DETCHEM$^{\text{PBR}}$).

## Overview

PBR runs a packed-bed reactor simulation (geometry, process conditions, sections, optional surface chemistry). Configure the case with typed parameter dicts, then call `.run()`.

## Public API

Import from `detchem.pbr`:

| Symbol | Role |
| --- | --- |
| `PBR` | Driver class |
| `PBRParameters` | Top-level input parameters |
| `PBRGeometry` | Bed / reactor geometry |
| `PBRProcess` | Process conditions |
| `PBRInitial` | Inlet / initial state |
| `PBRSection` | Axial sections |
| `PBRWall` | Wall conditions |
| `PBRSolver` | Numerics |
| `SurfaceModelParameters` / `ChemsurfParams` | Surface model |
| `PBROutput` / `PBROutputParams` | Output options |
| `PBRResult` | Structured run result |

```python
from detchem.pbr import (
    PBR,
    PBRParameters,
    PBRResult,
)
```

## Construction

`PBR` requires `parameters` and `species_database`. Attach surface chemistry when the bed uses a catalytic mechanism.

```python
driver = PBR(
    parameters=PBRParameters(...),
    species_database=spec_db,
    # surface / mechanisms as required
)
```

## Parameters

Mutual exclusions: `initial.molefracs` **or** `initial.massfracs`. At most one of `surface_model.mixed_diff`, `random_pore`, `molecular_diff`, `knudsen_diff`.

With a surface mechanism attached, omitting `surface_model` injects `Fcatgeo=1.0` and `chemsurf.time=1.0`. Other omitted keys → DETCHEM defaults. Section `Fcat_geo` is DETCHEM `Fcat/geo`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `geometry.reactor` | `str` | omit → DETCHEM | Reactor shape (e.g. `cylindrical`). |
| `geometry.radius` | `float \| str` | omit → DETCHEM | Reactor / bed radius. |
| `geometry.second_dimension` | `float \| str` | omit → DETCHEM | Second geometric dimension when required. |
| `geometry.sections[].length` | `float \| str` | *(required)* | Axial section length. |
| `geometry.sections[].wall_temp` | `float \| str` | omit → DETCHEM | Section wall temperature. |
| `geometry.sections[].ignition_temp` | `float \| str` | omit → DETCHEM | Ignition / light-off temperature. |
| `geometry.sections[].gas_chem` | `bool` | omit → DETCHEM | Enable gas-phase chemistry in the section. |
| `geometry.sections[].surf_chem` | `bool` | omit → DETCHEM | Enable surface chemistry in the section. |
| `geometry.sections[].mechID` | `int` | omit → DETCHEM | Mechanism index when multiple mechanisms are used. |
| `geometry.sections[].particle_geometry` | `str` | omit → DETCHEM | Particle shape descriptor. |
| `geometry.sections[].Fcat_geo` | `float \| str` | omit → DETCHEM | Catalytic / geometric area factor for the section. |
| `geometry.sections[].particle_diameter` | `float \| str` | omit → DETCHEM | Particle diameter. |
| `geometry.sections[].particle_length` | `float \| str` | omit → DETCHEM | Particle length (non-spherical). |
| `geometry.sections[].porosity` | `float \| str` | omit → DETCHEM | Bed porosity in the section. |
| `geometry.sections[].particle_therm_conductivity` | `float \| str` | omit → DETCHEM | Particle thermal conductivity. |
| `geometry.sections[].area_to_volume_ratio` | `float \| str` | omit → DETCHEM | Particle area-to-volume ratio. |
| `geometry.sections[].pressure_drop_method` | `int` | omit → DETCHEM | Pressure-drop correlation selector. |
| `geometry.sections[].emissivity` | `float \| str` | omit → DETCHEM | Section emissivity. |
| `geometry.wall.wall_thickness` | `float \| str` | omit → DETCHEM | Reactor wall thickness. |
| `geometry.wall.thermal_conductivity_wall` | `float \| str` | omit → DETCHEM | Wall thermal conductivity. |
| `geometry.wall.heat_trans_coeff_outside` | `float \| str` | omit → DETCHEM | Outside heat-transfer coefficient. |
| `geometry.wall.overall_heat_trans_coeff` | `float \| str` | omit → DETCHEM | Overall heat-transfer coefficient. |
| `geometry.wall.heat_flux` | `float \| str` | omit → DETCHEM | Imposed wall heat flux. |
| `geometry.wall.jacket_diameter` | `float \| str` | omit → DETCHEM | Jacket diameter. |
| `geometry.wall.wall_nusselt_number_method` | `int` | omit → DETCHEM | Wall Nusselt-number method. |
| `geometry.wall.fluid_solid_transfer_cal_method` | `int` | omit → DETCHEM | Fluid–solid transfer calculation method. |
| `geometry.wall.radial_solid_cal_method` | `int` | omit → DETCHEM | Radial solid heat-transfer method. |
| `geometry.wall.radial_fluid_cal_method` | `int` | omit → DETCHEM | Radial fluid heat-transfer method. |
| `geometry.wall.Biot_number_cal_method` | `int` | omit → DETCHEM | Biot-number calculation method. |
| `geometry.wall.Overall_U_cal_method` | `int` | omit → DETCHEM | Overall-U calculation method. |
| `geometry.wall.plug_wall_heat_trans_method` | `int` | omit → DETCHEM | Plug-wall heat-transfer method. |
| `initial.T` | `float \| str` | *(required)* | Inlet / initial temperature. |
| `initial.velocity` | `float \| str` | *(required)* | Inlet velocity. |
| `initial.P` | `float \| str` | omit → DETCHEM | Inlet / initial pressure. |
| `initial.molefracs` | `dict[str, float\|str]` | omit → DETCHEM | Inlet mole fractions (`*` allowed). |
| `initial.massfracs` | `dict[str, float\|str]` | omit → DETCHEM | Inlet mass fractions (`*` allowed). |
| `process.isothermal` | `bool` | omit → DETCHEM | Isothermal energy treatment. |
| `process.adiabatic` | `bool` | omit → DETCHEM | Adiabatic energy treatment. |
| `process.mass_transfer` | `bool` | omit → DETCHEM | Enable mass-transfer limitations. |
| `process.cov_relax` | `float \| str` | omit → DETCHEM | Coverage relaxation factor. |
| `process.pseudo_homogeneous` | `bool` | omit → DETCHEM | Pseudo-homogeneous bed model. |
| `process.T_solid_balance` | `bool` | omit → DETCHEM | Solve solid energy balance. |
| `process.continuity_eq` | `bool` | omit → DETCHEM | Solve continuity equation. |
| `process.axial_T_profile` | `bool` | omit → DETCHEM | Use axial temperature profile mode. |
| `process.shell_side_energy_equation` | `bool` | omit → DETCHEM | Shell-side energy equation. |
| `process.surf_units_mol_m3_sec` | `bool` | omit → DETCHEM | Surface rates in mol/(m³·s). |
| `process.pressure_drop_eq` | `bool` | omit → DETCHEM | Solve pressure-drop equation. |
| `process.real_gas` | `bool` | omit → DETCHEM | Real-gas properties. |
| `t_profile` | `list[[z, T]]` | — | Axial temperature profile points. |
| `solver.atol` | `float \| str` | omit → DETCHEM | Absolute solver tolerance. |
| `solver.rtol` | `float \| str` | omit → DETCHEM | Relative solver tolerance. |
| `solver.h` | `float \| str` | omit → DETCHEM | Initial step size. |
| `solver.hmax` | `float \| str` | omit → DETCHEM | Maximum step size. |
| `solver.max_iter` | `float \| str` | omit → DETCHEM | Maximum iterations. |
| `solver.IPos` | `int` | omit → DETCHEM | Solver positioning / index flag. |
| `output.fileNr` | `int` | omit → DETCHEM | Output file number suffix. |
| `output.dz_out` | `float \| str` | omit → DETCHEM | Axial output spacing. |
| `output.write_molefractions` | `bool` | omit → DETCHEM | Write mole-fraction profiles. |
| `output.write_massfractions` | `bool` | omit → DETCHEM | Write mass-fraction profiles. |
| `output.write_coverages` | `bool` | omit → DETCHEM | Write coverage profiles. |
| `output.write_concentrations` | `bool` | omit → DETCHEM | Write concentration profiles. |
| `output.write_transfer_coeff` | `bool` | omit → DETCHEM | Write transfer-coefficient profiles. |
| `output.write_flow_number` | `bool` | omit → DETCHEM | Write flow-number profiles. |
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

See the [PBR guide](../guides/pbr.md) for a worked example.

## Running

```python
result: PBRResult = driver.run()
```

## Results and outputs

Describe `PBRResult` fields and which DETCHEM output files are written when enabled.

## Related

- [PBR guide](../guides/pbr.md)
- Examples under `examples/pbr/` in the repository
