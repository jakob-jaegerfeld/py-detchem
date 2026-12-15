# Species and mechanism input

Manual §3.4–3.7. Declares chemical species and reaction systems shared by batch, channel, and most other apps. Equil uses a simplified species list inside `<EQUIL>`; see [equil INPUT](../equil/INPUT.md).

Recommended split: `species.inp` and `mech.inp` included from the application file:

```text
{include species.inp}
{include mech.inp}
```

## `<SPECIES>`

Exactly **one** gas-phase ensemble; up to several **surface** ensembles (memory limit often **5**); any number of **condensed** phases; optional **third-body** sets.

```text
<SPECIES>
<GASPHASE>
NO O2 NO2 O N2
</GASPHASE>
<SURFACE name="Pt" mol/cm2=2.72e-9>
PT(s) O(s) NO2(s) NO(s)
<INITIAL>
PT(s) *
O(s) 0.01
NO(s) 0.08
</INITIAL>
</SURFACE>
<PHASE liquid>
H2O(l) 998
</PHASE>
<THIRD-BODY>
M = 0.4 O2 + 0.4 N2
</THIRD-BODY>
</SPECIES>
```

### Subsections

| tag | content |
| --- | --- |
| `<GASPHASE>` | Space-separated gas species |
| `<SURFACE>` | Surface species; **site density** required: `mol/cm2=d` or `mol/m2=d`; optional `name=` (≤8 chars) |
| `<PHASE>` | Condensed species; optional `name=`; each line: species + density **kg/m³** |
| `<THIRD-BODY>` | Global third-body efficiencies for mechanisms (e.g. `M = 0.4 O2 + 0.4 N2`) |
| `<INTRINSIC SURFACE>` | SOC-linked surface species; same options as `<SURFACE>`; no thermdata/moldata |

### Surface options

- **`name=`** — distinguish Pt, Rh, etc. (matches `<MECHANISM>` / `<SURFACE name="…">`).
- **Multi-site species** — suffix `* n` on the species line (e.g. `NO2(s) * 2` occupies two sites).
- **`<INITIAL>`** — coverages; one species may use `*` (remainder to unity). Omitted `<INITIAL>` ⇒ empty surface (vacancies coverage 1). Zero-coverage species need not be listed.
- **Monolayers** — `validate_unity=no` and initialized layer counts (manual example with `Cde`); do not mix `*` with that monolayer pattern.

**Third-body precedence:** definitions in the **mechanism file** override `<THIRD-BODY>` in `<SPECIES>`.

## `<MECHANISM>`

Zero or one **gas-phase** mechanism; zero or more **surface** mechanisms (default limit 5). Surface blocks use matching `name=` (≤8 chars). Multiple **`file=`** lines may list several external files per phase.

Classic style (external files only):

```text
<MECHANISM>
<GASPHASE>
file="gasphase"
</GASPHASE>
<SURFACE name="Pt">
file="surface1"
file="surface2"
</SURFACE>
</MECHANISM>
```

Reactions may also be defined **inline** in the modern free-form syntax (same file). External gas/surface mechanism files (§3.4–3.5) use a **legacy fixed-column** layout and cannot be `{include}`’d as structured input—they are referenced only via `file=`.

### Mechanism subsection capabilities

| block | role |
| --- | --- |
| `<GASPHASE>` / `<SURFACE>` | `file=`, `<REACTION>`, `<LINDEMANN>`, `<TROE>`, `<SRI>`, `<PLOG-Reaction>`, `<STICK>`, `<COV>`, `<UDF>`, `<UDF-Reaction>`, `<GLOBAL>` (obsolete) |
| `<HOMOGENEOUS>` / `<LIQUID>` | Condensed-phase reactions (same reaction types as gas) |
| `<INTERPHASE>` | Boundary reactions; `file=`, `<REACTION>`, `<STICK>`, … |
| `<SURFACE>` | `allow spillover=y` before first spill-over reaction (see below) |
| `<SURFACE>` | `MotzWise` — Motz–Wise correction for stick reactions |

Surface **`allow spillover=y`**: spill-over between surface **types** is disabled by default; enable only when adsorption sites model the same physical surface with different site densities and shared `Fcat/geo`.

## Reaction strings (inline format)

Separate names, coefficients, and operators with **at least one blank**:

```text
O2 + H = O + OH
CH4 + 2 O2 > CO2 + 2 H2O
```

- **`+`** between reactants or products; **`>`** irreversible, **`=`** reversible.
- Gas-phase: non-integer stoichiometry allowed; balance checked to ~1e-6.
- Elementary surface reactions: max three reactants and three products (use global/UDF to bypass).

### `<REACTION>` (Arrhenius)

```text
<REACTION>
NO2 + NO2 = NO + NO + O2
A/cm_units = 1.6e12
Ea = 109.19 [kJ/mol]
</REACTION>
```

Declare **A**, **beta** (default 0), **Ea** with explicit units where possible. Pre-exponential options include `A/SIunits`, `A/cm_units`, and Ea as `Ea`, `Ea/J mol`, `Ea/kJ mol`, `Ea/R`. **`cflag`** for sensitivity marking (app-specific).

Gas rates in published external files use **mol/cm³** and modified Arrhenius (eq. 2.55). Surface rates use mol/cm³ (gas) and mol/cm² (surface).

### Pressure-dependent gas reactions

Third-body **M** must appear on **both** sides.

- **`<LINDEMANN>`** — `A_inf`, `beta_inf`, `Ea_inf` and `A_0`, `beta_0`, `Ea_0` (with `_/cm_units` or SI variants).
- **`<TROE>`** — low/high Arrhenius sets plus `alpha`, `T***`, `T*`, `T**` [K].
- **`<SRI>`** — low/high sets plus `a`, `b`, `c`, optional `d`, `e`.
- **`<PLOG-Reaction>`** — tabulated `(p, A, beta, Ea)` in `<PLOG>` lines (ascending pressure; log interpolation eq. 2.71; duplicate pressure = sum of two Arrhenius terms; defaults `p_unit`, `c_unit`, `Ea_unit`).

Legacy file equivalent: `LOW` / `TROE` lines after the reaction row (example in [_raw/general-input.txt](../_raw/general-input.txt)).

### `<STICK>` (surface adsorption)

Exactly **one** gas-phase species on the left. Parameter **`S0`** (initial sticking coefficient); optional `beta`, `Ea`. No stoichiometric coefficients in the equation string.

### `<COV>` (coverage dependence)

Within `<REACTION>` or `<STICK>`:

```text
<COV> O(s) epsilon=70 [kJ/mol] mu=-1 </COV>
```

Modifies rate by θ^μ and exp(ε θ / RT) (eq. 2.73–2.74). Omitted `mu` or `epsilon` default to 0.

### `<UDF>` and `<UDF-Reaction>`

`<UDF>` worksheet: assignments per line; predefined symbols include `T`, `p`, `R`, `c_<species>`, `X_<species>`, `Y_<species>`, `theta_<species>`, `deltaPhi`. Species names in UDFs should use alphanumerics and underscore (e.g. `CO_s` not `CO(s)`).

`<UDF-Reaction>` ties a reaction string to a worksheet variable for the rate. For **`Fcatgeo`** scaling with UDF global rates, include the catalyst surface species on the reaction (manual §3.8.2).

## Classic external mechanism files (§3.4–3.5)

Still loaded via `file=` when not inlined.

**Gas file:** one reaction per line; `=` or `>`; max three species per side, five total; names ≤8 chars; kinetics `E10.3`, `F7.1`, `F10.1` (A, β, Ea in kJ/mol); concentrations in **mol/cm³**. **`M(n)`** third bodies; trailing **`COLLISION EFFICIENCIES:`** section. **`END`** markers.

**Surface file:** first line must begin with **`SURF`**. **`STICK`** line before adsorption row uses sticking coefficient as first kinetic column. **`$species`** lines below reactions give μ and ε coverage tweaks. Rates: gas mol/cm³, surface mol/cm².

## Obsolete features

- **`<GLOBAL>`** with `<ARRHENIUS>` or **`userID`** (Fortran user subroutine)—prefer inline `<REACTION>` or `<UDF-Reaction>`.
- **`<INHIBITION-FACTOR>`** at `<MECHANISM>` level for global rates—prefer UDF.
