# DETCHEMPBR input (`pbr.inp`)

Shared species, mechanism, surface models: [_shared/README.md](../_shared/README.md).

The input file begins with species and mechanism definitions (inline or `{include …}`), plus `thermdata` and `moldata` in the run directory. An optional `<SURFACE-MODEL>` block may appear before `<PBR>` (washcoat / CHEMSURF / Fcatgeo).

Primary key spellings below prefer **examples** (underscores); spaced manual forms are listed as aliases.

## `<PBR>`

Child tags (typical order in examples): `<GEOMETRY>`, `<INITIAL>`, `<PROCESS>`, optional `<T-PROFILE>`, `<SOLVER>`, `<OUTPUT>`. Manual also documents optional `<REACTION-FLOW>` and `<CUSTOM>`.

## `<GEOMETRY>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `reactor` | string | no | `cylindrical` | — | — |
| `radius` | float | — | — | — | m |
| `second_dimension` | float | no | — | `second dimension` | m |

`reactor` options: `cylindrical`, `square duct` / `square_duct`, `rectangular duct` / `rectangular_duct`, `equi triangle`, `hexagonal`. For non-cylindrical shapes, `radius` is the side length. `second_dimension` applies only to rectangular ducts.

Nested: one or more `<SECTION>` (default up to 25); optional `<WALL>` (optional nested `<COOLANT>`).

### `<SECTION>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `length` | float | — | — | — | m |
| `wall_temp` | float | — | — | `wall temp` | K |
| `ignition_temp` | float | no | 0 | `ignition temp` | K |
| `gas_chem` | bool | no | yes | `gas chem` | — |
| `surf_chem` | bool | no | no | `surf chem` | — |
| `mechID` | int | no | 1 | — | — |
| `particle_geometry` | string | no | `spherical` | `particle geometry` | — |
| `Fcat/geo` | float | no | 1 | `Fcatgeo` (section) | — |
| `particle_diameter` | float | — | — | `particle diameter` | m |
| `particle_length` | float | no | — | `particle length` | m |
| `porosity` | float | — | — | — | — |
| `particle_therm_conductivity` | float | no | internal | `particle therm conductivity` | W/m/K |
| `area_to_volume_ratio` | float | no | — | `area to volume ratio` | 1/m |
| `pressure_drop_method` | int | no | 1 | `pressure drop method` | — |
| `emissivity` | float | no | 1.0 | — | — |

`particle_geometry`: `spherical` / `sphere`, `cylindrical`. Section `Fcat/geo` multiplies SURFACE-MODEL `Fcatgeo`.

### `<WALL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `wall_thickness` | float | no | 0 | `wall thickness` | m |
| `thermal_conductivity_wall` | float | no | — | `thermal conductivity wall` | W/m/K |
| `heat_trans_coeff_outside` | float | no | — | `heat trans coeff outside` | W/m²/K |
| `overall_heat_trans_coeff` | float | no | auto | `overall heat trans coeff` | W/m²/K |
| `heat_flux` | float | no | — | `heat flux` | W/m² |
| `jacket_diameter` | float | no | — | `jacket diameter` | m |
| `wall_nusselt_number_method` | int | no | 3 | `wall nusselt number method` | — |
| `fluid_solid_transfer_cal_method` | int | no | 2 | `fluid solid transfer cal method` | — |
| `radial_solid_cal_method` | int | no | 1 | `radial solid cal method` | — |
| `radial_fluid_cal_method` | int | no | 2 | `radial fluid cal method` | — |
| `Biot_number_cal_method` | int | no | 2 | `Biot number cal method` | — |
| `Overall_U_cal_method` | int | no | 1 | `Overall U cal method` | — |
| `plug_wall_heat_trans_method` | int | no | 4 | `plug wall heat trans method` | — |

### `<COOLANT>` (optional; under WALL)

Used when `shell_side_energy_equation=y` in `<PROCESS>`. See `_raw/pbr.txt` §13.4.4 for the full property list (`coolant_phase_type`, Cp polynomials, viscosity, mass flow / velocity, etc.).

## `<INITIAL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T` | float | — | — | — | K |
| `P` | float | no | 1e5 | — | Pa |
| `velocity` | float | — | — | — | m/s |

One of `<MOLEFRAC>` or `<MASSFRAC>` (species lines; `*` balances remainder). Velocity is the actual inlet velocity at the given T and P.

## `<PROCESS>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `isothermal` | bool | no | yes | — | — |
| `adiabatic` | bool | no | no | — | — |
| `mass_transfer` | bool | no | no | `mass transfer` | — |
| `cov_relax` | float | no | 1.0 | `cov relax` | — |
| `pseudo_homogeneous` | bool | no | no | `pseudo homogenous`, `pseudo_homogenous` | — |
| `T_solid_balance` | bool | no | no | `T solid balance` | — |
| `continuity_eq` | bool | no | yes | `continuity eq` | — |
| `axial_T_profile` | bool | no | no | `axial T profile` | — |
| `shell_side_energy_equation` | bool | no | no | `shell side energy equation` | — |
| `surf_units_mol_m3_sec` | bool | no | no | `surf units mol m3 sec` | — |
| `pressure_drop_eq` | bool | no | no | `pressure drop eq` | — |
| `real_gas` | bool | no | no | `real gas` | — |

## `<T-PROFILE>`

Requires `axial_T_profile=y`. Pairs of `z [m]`, `T [K]` (piecewise linear **gas** isothermal zones; not wall Tw).

## `<SOLVER>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `atol` | float | no | 1e-6 | — | — |
| `rtol` | float | no | 1e-6 | — | — |
| `h` | float | no | 1e-10 | — | m |
| `hmax` | float | no | none | — | m |
| `max_iter` | float | no | unlimited | `max iter` | — |
| `IPos` | int | no | 1 | — | — |

## `<OUTPUT>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `fileNr` | int | no | 1 | — | — |
| `dz_out` | float | no | none | `dz out` | m |
| `write_molefractions` | bool | no | yes | `write molefractions` | — |
| `write_massfractions` | bool | no | no | `write massfractions` | — |
| `write_coverages` | bool | no | no | `write coverages` | — |
| `write_concentrations` | bool | no | no | `write concentrations` | — |
| `write_transfer_coeff` | bool | no | no | `write transfer coeff` | — |
| `write_flow_number` | bool | no | no | `write flow number` | — |

## `<REACTION-FLOW>` / `<CUSTOM>`

Optional; see `_raw/pbr.txt`. Not exercised by current `examples/pbr/` cases.
