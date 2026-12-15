# DETCHEMEQUIL input (`equil.inp`)

Shared thermo/mol data and conventions: [_shared/README.md](../_shared/README.md).

DETCHEMEQUIL requires `equil.inp`, thermodynamic data in `thermdata`, and molecular properties in `moldata`, all in the run directory. Parts of `equil.inp` (for example the species list) may live in a separate file and be pulled in with an include statement.

For the `thermdata` format see manual chapter 3.2. Each species’ first line must carry atomic composition in the fixed columns (symbols at columns 25, 30, 35, and 40; up to two characters per element plus a three-column integer count). Example line from the manual:

`CH3O C 1H 3O 1 0G 300.000 5000.000 1`

## `<EQUIL>`

Root block for a single equilibrium calculation (or a temperature sweep when `<T>` is used).

### Child tags

| tag | required | notes |
| --- | --- | --- |
| `<SPECIES>` | yes | Space-separated gas-phase species names. |
| `<CONDENSED>` | no | Condensed-phase species and bulk densities. |
| `<MOLEFRAC>` | conditional | Initial composition as mole fractions (use this **or** `<MASSFRAC>`, not both). |
| `<MASSFRAC>` | conditional | Initial composition as mass fractions. |

### `<SPECIES>`

Body: one line of species names separated by spaces (no per-species keys).

### `<CONDENSED>`

One species per line: name, then density.

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| *(line)* species name | string | yes | — | — | — |
| *(line)* density | float | yes | — | — | kg/m³ |

Example from the manual: `C 2260`.

### `<MOLEFRAC>` / `<MASSFRAC>`

One species per line: name, then fraction. The manual example uses `*` on one species to fill the remainder (e.g. `N2 *`).

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| *(line)* species name | string | yes | — | — | — |
| *(line)* fraction | float or `*` | yes | — | — | — |

### Scalar members (inside `<EQUIL>`)

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T` | float | conditional | `298` | `temperature` | K |
| `<T>` | block | conditional | — | `<TEMPRATURES>` | K |
| `p` | float | no | `101325` | `pressure` | Pa |
| `V` | float | no | `1e-3` | `volume` | m³ |
| `atol` | float | no | `1e-30` | — | mol/m³ |
| `rtol` | float | no | `1e-6` | — | — |
| `Ttol` | float | no | `0.1` | — | K |
| `const` | two tokens | yes | — | — | — |

**Temperature:** set either `T=` / `temperature=` **or** a temperature list/range in `<T>` / `<TEMPRATURES>`, not both. Range syntax from the manual:

```text
<T> from 500 to 1200 step 50 </T>
```

**Constraints (`const`):** choose exactly two held properties from `p`, `V`, `T`, `S`, `H`. Classical equilibrium: `const p T`. Adiabatic constant-pressure case: `const H p`. Do not combine `T` and `H` (enthalpy is temperature-only for ideal mixtures).

Example: `const p T`.
