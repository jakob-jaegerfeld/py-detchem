# DETCHEMBATCH input (`batch.inp`)

Shared species, mechanism, and preprocessor rules: [_shared/README.md](../_shared/README.md).

Before running DETCHEMBATCH, prepare `batch.inp`. The file starts with species and mechanism definitions (inline or `{include …}`). Files `thermdata` and `moldata` must be in the run directory, or include pre-processed `detchem.inp`.

The program supports four batch reactor setups: (1) user-defined volume and temperature profiles, (2) user-defined pressure and temperature profiles, (3) user-defined volume profile with isenthalpic or adiabatic conditions, (4) user-defined pressure profile with isenthalpic or adiabatic conditions.

## Reactor mode (mutually exclusive)

| rule | detail |
| --- | --- |
| Pressure vs volume | Specify either a user pressure profile **or** a user volume profile, not both. |
| Temperature | Either a `<T_PROFILE>` **or** `<CONST_QUANTITY>` (adiabatic / isenthalpic), not both approaches for the same run. |
| Initial value without profile | If a parameter has **no** time profile, give its initial value: `p/Pa` (or `pressure`) when using `<V_PROFILE>`; `V/m3` (or `volume`) when using `<P_PROFILE>`; `T/K` in `<CONST_QUANTITY>` for adiabatic/isenthalpic cases. |
| Profile + initial same parameter | User profile and initial value for the same quantity (`p`, `V`, or `T`) together is ambiguous and errors. |

Profiles are pairs per line: **time** [s], then **value** (`p` [Pa], `V` [m³], or `T` [K]). Times must strictly increase. Any number of pairs; a single pair holds the parameter constant. Intermediate values use linear interpolation.

Adiabatic/isenthalpic runs use `<CONST_QUANTITY>`. For adiabatic-isobaric problems either `const_quantity` value works; the manual recommends `H` for faster convergence and accuracy.

## `<BATCH>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `solver_id` | int | no | `0` | `solver` (`LIMEX`, `DAESOL`) | — |
| `p/Pa` | float | conditional | — | `pressure` | Pa |
| `V/m3` | float | conditional | — | `volume` | m³ |
| `A/m2` | float | — | — | `surface area` | m² |
| `time` | float | yes | — | — | s |
| `ini surf` | bool | no | no | — | — |
| `cov relax` | float | no | `1` | — | — |
| `atol` | float | no | `1e-12` | — | mol/m³ |
| `rtol` | float | no | `1e-6` | — | — |
| `h` | float | no | `1e-10` | — | s |
| `hmax` | float | no | solver chooses | — | s |
| `daesol ESW` | float | no | `1.0e-02` | — | — |
| `daesol ETA` | float | no | `1.0e-11` | — | — |

`ini_surf`: equilibrium surface coverages at initialization; **LIMEX only** (`solver_id=0`).

`daesol ESW` / `daesol ETA`: used by DAESOL; defaults are fine for simple gas-phase cases; for stiff gas/surface systems the manual suggests `daesol ESW` roughly `1e-2` → `1e-7` and `daesol ETA` roughly `1e-10` → `1e-14`.

### Child tags

| tag | purpose |
| --- | --- |
| `<MOLEFRAC>` | Initial gas-phase mole fractions (species name, value per line). |
| `<MASSFRAC>` | Initial gas-phase mass fractions. |
| `<COVERAGE>` | Initial surface coverages (default: from `<SPECIES>`). |
| `<V_PROFILE>` | Time-dependent volume; pairs: time [s], volume [m³]. |
| `<P_PROFILE>` | Time-dependent pressure; pairs: time [s], pressure [Pa]. |
| `<T_PROFILE>` | Time-dependent temperature; pairs: time [s], temperature [K]. |
| `<CONST_QUANTITY>` | Isenthalpic or adiabatic conditions (see below). |
| `<OUTPUT>` | Output switches (see below). |
| `<SENSITIVITY>` | Sensitivity analysis (**DAESOL only**). |

Tag names in the manual also appear as `<V Profile>`, `<p Profile>`, `<T Profile>`, `<CONST QUANTITY>`; examples use underscore forms such as `<V_PROFILE>`.

## `<CONST_QUANTITY>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T/K` | float | yes | — | `temperature` | K |
| `const quantity` | enum | no | `H` | `const_quantity` | — |
| `surf thermdata` | bool | no | `n` | `surf_thermdata` | — |

`const quantity`: `H` = isenthalpic, `Q` = adiabatic.

`surf thermdata`: include thermodynamic data for surface species (`y`) or not (`n`).

## `<OUTPUT>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `mole` | bool | no | `y` | — | — |
| `concentration` | bool | no | `n` | — | — |
| `mole fraction` | bool | no | `n` | `mole_fractions` | — |
| `mass fraction` | bool | no | `n` | `mass_fractions` | — |
| `fileNr` | int | no | `1` | — | — |
| `dt out` | float | no | none | `dt_out` | s |
| `monitor` | int | no | `0` | — | — |

`monitor`: `0` = no integration time on screen; `1` = time column on screen.

## `<SENSITIVITY>` (DAESOL only)

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `complete` | bool | no | `n` | — | — |
| `absolute sensitivity` | bool | no | `n` | — | — |
| `relative sensitivity` | bool | no | `n` | — | — |
| `d(n i)/d(lnp j)` | bool | no | `y` | — | — |
| `threshold lnp` | float | no | `1000` | — | — |

`complete=y`: sensitivities for all kinetic parameters; `complete=n`: only mechanism reactions flagged with `*` before the first kinetic parameter (column 45).

`d(n_i)/d(ln_p_j)=y`: compute sensitivities with respect to ln pⱼ (eq. 8.8); otherwise absolute sensitivities. Relative sensitivities follow from these; the manual recommends `d(n i)/d(lnp j)=y` for mechanism development.

`threshold_lnp`: when `d(n i)/d(lnp j)=y`, only parameters with pⱼ > threshold are included.
