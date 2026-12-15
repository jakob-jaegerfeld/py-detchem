# DETCHEMCHANNEL input (`channel.inp`)

Shared species, mechanism, surface models: [_shared/README.md](../_shared/README.md).

The input file begins with species and mechanism definitions (inline or `{include …}`), plus `thermdata` and `moldata` in the run directory—or `{include detchem.inp}`. An optional `<SURFACE-MODEL>` block (e.g. washcoat include) may appear before `<CHANNEL>`; washcoat is **not** activated by inclusion alone—use the `washcoat` member under `<SECTION>`.

## `<CHANNEL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `Version` | string | no | — | — | — |
| `name` | string | no | none | — | — |

Attribute `Version` is not evaluated. Member `name` is only required for multi-channel setups with DETCHEMMONOLITH.

Child tags (order): `<BASICS>` (must be first), `<SECTION>`, `<SOLVER>`, `<TOLERANCE>`, `<OUTPUT>`, `<INLET>`, `<TPROFILE>`.

## `<BASICS>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `title` | string | no | `DETCHEM-CHANNEL` | — | — |
| `planar` | bool | no | no | — | — |
| `ngrid` | int | — | — | — | — |
| `zmin` | float | no | 0 | — | m |
| `zmax` | float | — | — | `length` | m |
| `rmin` | float | no | 0 | `inner radius` | m |
| `rmax` | float | — | — | `radius` | m |
| `diameter` | float | — | — | — | m |

Use `rmin` for annular (inner wall) geometry. Cylindrical channels are the primary model; annular reactors use inner and outer walls.

## `<SECTION>`

Up to five sections (default limit). Each section may contain `<WALL>` and, for annular channels, `<INWALL>` (default: none).

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `to` | float | no | `zmax` | — | m |
| `gaschem` | bool | no | no | — | — |
| `washcoat` | — | no | — | — | — |

Activate washcoat models with `washcoat` when a washcoat definition is supplied upstream.

### `<WALL>` / `<INWALL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `boundary` | bool | no | yes | — | — |
| `surfchem` | bool | no | no | — | — |
| `adiabatic` | bool | no | no | — | — |
| `Fcatgeo` | float | no | 1 | — | — |
| `mechanism` | string | no | first surface mechanism in `<MECHANISM>` | — | — |

`Fcatgeo` scales catalytic vs geometric surface area for the section (all surface types equally). If also set in `<SURFACE-MODEL>`, both factors multiply. Not passed to higher-order apps using transient coverages.

## `<SOLVER>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `hini` | float | no | 1e-10 | — | m |
| `hmin` | float | no | 1e-20 | — | m |
| `hmax` | float | no | `zmax` | — | m |
| `chemmax` | int | no | unlimited | — | — |
| `p relax` | float | no | 1e-10 | — | m |
| `bulk` | string | no | none | — | — |

`bulk`: diluent species with no transport equation; mass fraction balances to unity (recommended last in the gas-phase list).

## `<TOLERANCE>` (optional)

Nested tags (each may set tolerances for the listed quantity):

| tag | quantity | unit |
| --- | --- | --- |
| `<MDOT>` | mass flux | kg/s |
| `<PDOT>` | momentum flux | kg·m/s² |
| `<HDOT>` | enthalpy flux | J/s |
| `<RADIUS>` | radial grid | m |
| `<TEMPERATURE>` | temperature | K |

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `atol` | float | — | — | — | — |
| `rtol` | float | — | — | — | — |

## `<OUTPUT>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `outg` | bool | no | no | — | — |
| `outs` | bool | no | no | — | — |
| `outflux` | bool | no | no | — | — |
| `Sherwood` | bool | no | no | — | — |
| `summary` | bool | no | no | — | — |
| `file` | int | no | 1 | — | — |
| `copy` | bool | no | no | — | — |
| `minstep` | float | no | none | — | m |
| `monitor` | int | no | 0 | — | — |
| `molefrac` | bool | no | no | — | — |
| `paraviewOut` | bool | no | no | — | — |

`monitor`: `0` = none, `1` = integration progress, `2` = extended screen output.

The current DETCHEMCHANNEL binary may also write **`rates.txt`**; that file is not listed in the manual and is not controlled by any member above. See [OUTPUT.md](./OUTPUT.md#undocumented-binary-output).

## `<INLET>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T0` | float | — | — | `temperature` | K |
| `u0` | float | — | — | `velocity` | m/s |
| `p` | float | no | 101325 | `pressure` | Pa |

`u0` is physical inlet velocity at `T0` and `p` (convert volume flow yourself).

### `<MOLEFRAC>` / `<MASSFRAC>`

Body: species name and fraction per line; `*` marks the balancing species.

## `<TPROFILE>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `ignite at` | float | no | 0 | — | K |
| `ignore below` | float | no | 0 | — | K |
| `adiabatic` | bool | no | no | — | — |

| tag | content |
| --- | --- |
| `<DISCRETE>` | Pairs: `z` [m], `T` [K] — piecewise constant; one pair = uniform wall `T`. |
| `<LINEAR>` | Pairs: `z` [m], `T` [K] — piecewise linear; at least two pairs. |
| `<ISOTHERM>` | One temperature [K] per line; multiple channel runs; output `file` number increments per run. |

With `adiabatic`, no profile is required (avoid with DETCHEMMONOLITH). `ignite at` sets a minimum temperature for chemical source terms; `ignore below` skips chemistry below the given `T`.
