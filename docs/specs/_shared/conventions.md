# Shared DETCHEM input conventions

Cross-cutting rules for `equil.inp`, `batch.inp`, and `channel.inp`. Shared vocabulary (species, mechanism, thermo, preprocessor) is documented under [_shared/](./README.md). Application blocks: [equil](../equil/INPUT.md), [batch](../batch/INPUT.md), [channel](../channel/INPUT.md).

## Run directory

Each executable expects its main input file in the **run directory** together with thermodynamic and molecular data:

| program | main input | auxiliary files |
| --- | --- | --- |
| DETCHEMEQUIL | `equil.inp` | `thermdata`, `moldata` |
| DETCHEMBATCH | `batch.inp` | `thermdata`, `moldata` (or pre-processed bundle via include) |
| DETCHEMCHANNEL | `channel.inp` | `thermdata`, `moldata` (or pre-processed bundle via include) |

Use matching species names across the main input, `thermdata`, and `moldata`. Override database paths with `{thermdata …}` / `{moldata …}` before `<SPECIES>` ([data-files.md](./data-files.md)).

## Typical layout (batch / channel)

1. Preprocessor lines (optional) — [input-preprocessor.md](./input-preprocessor.md)
2. `{include species.inp}` and `{include mech.inp}` (or inline `<SPECIES>`, `<MECHANISM>`) — [species-and-mechanism.md](./species-and-mechanism.md)
3. `<SURFACE-MODEL>` when surface chemistry or washcoat models apply — [surface-models.md](./surface-models.md)
4. Root application block (`<BATCH>`, `<CHANNEL>`, …)

Equil omits species/mechanism headers and uses `<EQUIL>` with an embedded species list (or include).

## Structure and syntax

- **Comments:** `#` or `!` to end of line; prefer `#`.
- **Blocks:** `<TAG> … </TAG>`; **members:** `name=value` or token lines (`const p T`).
- **Units:** SI at runtime; values may use **`number[unit]`** on the same line (DETCHEM ≥2.3). See [input-preprocessor.md](./input-preprocessor.md).
- Tag names may use **spaces** or **underscores** in the manual (`<T Profile>` ≡ `<T_PROFILE>`).
- Member **aliases** (e.g. `pressure` / `p`, `temperature` / `T`). Batch may embed units in keys (`p/Pa`, `V/m3`).

## Includes

**`{include path}`** splits species, mechanism, washcoat, or bundled input. **`{include detchem.inp}`** can replace separate thermo/species/mechanism setup where allowed.

Including washcoat (or other) fragments does **not** always activate that physics—e.g. channel needs **`washcoat`** under `<SECTION>` in addition to a washcoat include ([channel INPUT](../channel/INPUT.md), [surface-models.md](./surface-models.md)).

## Units and defaults

Internal SI: **K**, **Pa**, **m³**, **s**, **m**, **kg/m³**; amount-based tolerances often **mol/m³**.

Common defaults: **101325 Pa** (equil, channel inlet); equil **298 K** if `T` unset.

Classic mechanism **files** use **mol/cm³** concentrations and **kJ/mol** activation energies; inline `<REACTION>` members accept explicit `[kJ/mol]` and `A/cm_units` ([species-and-mechanism.md](./species-and-mechanism.md)).

## Gas-phase composition

- **`<MOLEFRAC>`** / **`<MASSFRAC>`:** one species per line; use **one** of mole or mass where required.
- **`*`:** balancing fraction to unity (equil, channel inlet, surface `<INITIAL>`).
- **Equil `<SPECIES>`:** one space-separated line of gas names (full multi-phase `<SPECIES>` is the batch/channel style).

## Booleans and numerics

- Logicals: **`y` / `n`** (sometimes `yes` / `no`).
- **Profiles:** pairs per line (independent variable, value). Batch time profiles: strictly increasing times; linear interpolation between knots unless documented otherwise.

## Exclusivity and constraints

Do not combine manual alternatives in one run (examples: equil `T=` vs `<T>` sweep; `<MOLEFRAC>` vs `<MASSFRAC>`; batch `<P_PROFILE>` vs `<V_PROFILE>`; `<T_PROFILE>` vs `<CONST_QUANTITY>`; profile plus initial value for the same `p`, `V`, or `T` in batch).

Equil **`const`:** exactly two held properties (e.g. `const p T`); not **`T`** and **`H`** together.

## Tolerances and solvers

**`atol`** / **`rtol`** defaults differ by program. Batch: **`solver_id`** / **LIMEX** vs **DAESOL**; some options are solver-specific ([batch INPUT](../batch/INPUT.md)).

## Output-related members

**`monitor`** meaning varies by program. Output toggles live under each app’s `<OUTPUT>` (or equivalent)—defaults are not unified.
