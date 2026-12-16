# DETCHEMCSTR input (`cstr.inp`)

Shared species, mechanism, and preprocessor rules: [_shared/README.md](../_shared/README.md).

Before running DETCHEMCSTR, prepare `cstr.inp`. The file starts with species and mechanism definitions (inline or `{include …}`). Files `thermdata` and `moldata` must be in the run directory, or include pre-processed `detchem.inp`. An optional `<SURFACE-MODEL>` block may appear before `<CSTR>` (see [_shared/surface-models.md](../_shared/surface-models.md)).

DETCHEMCSTR integrates homogeneous gas-phase and heterogeneous surface reactions in a continuous stirred tank reactor. Temperature modes are isothermal (`isothermal=y`) or non-isothermal adiabatic (`isothermal=n`, default).

## `<CSTR>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `p/Pa` | float | no | `100000` | `p`, `pressure` | Pa |
| `time` | float | yes | — | — | s |
| `volume` | float | no | `1` | — | m³ |
| `surface` | float | — | — | `surface area` | m² |
| `isothermal` | bool | no | no | — | — |
| `dT/s` | float | no | — | — | K/s |
| `dT/min` | float | no | — | — | K/min |
| `cov_relax` | float | no | `1` | `cov relax` | — |
| `ini_surf` | bool | no | no | `ini surf` | — |
| `thermal_coverage_contribution` | bool | no | no | `thermal coverage contribution` | — |
| `fileNr` | int | no | `1` | — | — |
| `dt_out` | float | no | none | `dt out` | s |
| `atol` | float | no | `1e-12` | — | mol/m³ |
| `rtol` | float | no | `1e-6` | — | — |
| `h` | float | no | `1e-10` | — | s |
| `UDF:volume` | string | no | — | — | — |

`isothermal=y`: hold reactor temperature constant at the initial `T`. `isothermal=n`: solve the enthalpy equation (adiabatic).

`dT/s` / `dT/min`: linear temperature ramp for TPD-style simulations.

`ini_surf`: call CHEMSURF for steady-state initial coverages before integration starts.

`thermal_coverage_contribution`: include surface species in the heat balance (requires reliable surface thermo).

`fileNr`: numeric suffix for `cstr***.plt` (e.g. `fileNr=1` → `cstr001.plt`). With `<CASCADE>`, each section starts numbering at 1.

`UDF:volume`: name of a variable defined in `<UDF>` used as reactor volume [m³] instead of constant `volume` (see below).

### Child tags

| tag | purpose |
| --- | --- |
| `<INITIAL>` | Initial reactor state (temperature, composition, coverages). |
| `<INLET>` | Inlet temperature, composition, and volume flux. |
| `<CASCADE>` | Optional tank-in-series (multiple CSTRs). |
| `<UDF>` | User-defined formulas (e.g. time-dependent volume). |

## `<INITIAL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T` | float | — | — | `temperature` | K |

### Child tags

| tag | purpose |
| --- | --- |
| `<MOLEFRAC>` | Initial gas-phase mole fractions (species name, value per line; `*` = balance). |
| `<MASSFRAC>` | Initial gas-phase mass fractions. |
| `<COVERAGE>` | Initial surface coverages (default: from `<SPECIES>`). |

Provide either `<MOLEFRAC>` or `<MASSFRAC>`, not both.

## `<INLET>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T` | float | — | — | `temperature` | K |
| `Vflux` | float | — | — | `volume flux`, `volume_flux` | m³/s |

`Vflux` is the inlet volume flux at the current temperature and pressure.

### Child tags

| tag | purpose |
| --- | --- |
| `<MOLEFRAC>` | Inlet gas-phase mole fractions. |
| `<MASSFRAC>` | Inlet gas-phase mass fractions. |

## `<CASCADE>`

Optional division of the reactor into a series of tanks. The simulation is run completely for each section; the outlet of one section becomes the inlet of the next. Total volume is the `volume` given on `<CSTR>`.

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `nsect` | int | yes | — | — | — |
| `aspect` | float | no | `1` | — | — |
| `reset_coverage` | bool | no | no | — | — |

`aspect`: size factor between consecutive reactors. `aspect=1` → equal volumes. `aspect>1` → volumes increase along the series (e.g. `1.1` → +10% each step); early tanks are smaller.

`reset_coverage=yes`: start each section with the same initial coverages (useful for storage reactions).

Cascade writes one `cstr***.plt` per section (numbering always starts at 1) plus `cascade.txt` (section index and cumulative volume fraction).

## User-defined volume (`<UDF>` + `UDF:volume`)

Instead of constant `volume`, declare formulas in `<UDF>` and set `UDF:volume` to the variable name. Value must be SI (m³). Default symbols: `t` (time), `T`, `p`, and `theta` + surface species name for coverages. Same worksheet style as mechanism UDFs ([_shared/species-and-mechanism.md](../_shared/species-and-mechanism.md)).
