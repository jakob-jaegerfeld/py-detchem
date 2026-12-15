# Input preprocessor and units

DETCHEM input files are parsed before the simulation reads block structure. Manual §3.1.

## Comments

Text after `#` or `!` on a line is a comment. Prefer `#`.

## Includes and file overrides

| command | when | effect |
| --- | --- | --- |
| `{include path}` | anywhere | Insert file contents |
| `{thermdata filename}` | before `<SPECIES>` | Override default thermo database name |
| `{moldata filename}` | before `<SPECIES>` | Override default molecular data name |

Default thermo/mol filenames are `thermdata` or `thermdata.txt`, and `moldata` or `moldata.txt`. See [data-files.md](./data-files.md).

## Variables and arithmetic

Define numeric variables:

```text
{define Tstep 25}
```

Evaluate expressions (operands and operator separated by blanks; operators `+`, `-`, `*`, `/`):

```text
{get v1 operator v2}
```

Operands are numeric literals (e.g. `5`, `1e10`, `-0.003`) or variable names.

## Series generation (`do`)

```text
{do value from value to}
{do value from value to step size}
```

If `step size` is omitted, the step is `1`. Example inside a block:

```text
{define Tstep 25}
<TPROFILE>
{do 300 400 Tstep}
</TPROFILE>
```

expands to `300 325 350 375 400`.

## Control flow

- **`{goto label name}`** — skip lines until matching **`{label label name}`** (forward jumps only).
- **`{ifdef variable name label name}`** — if `variable name` is defined (value ignored), jump to label; else continue.

## Bracket units (since DETCHEM 2.3)

Attach a unit to a numeric value on the **same line**:

```text
p=1[bar]
V=5[L]
T=473[K]
Vdot=2[L/min]
Cp=1.5[kJ/kg/K]
```

Rules:

- Unit symbols are **case-sensitive** (`[mm]` vs `[Mm]`).
- Exponents on symbols: `[cm3]`. Multiply with blank or `*`: `[N m]`, `[N*m]`. One `/` applies to the **next** symbol only; use `[J/kg/K]` or `[J kg-1 K-1]` for J/(kg·K).
- SI prefixes on prefixable units: `k`, `M`, `m`, `u` (micrometers: `[um]`, not `µm).
- Temperatures: `[K]`, `[°C]` / `[degC]`, `[°F]` / `[degF]`. For **temperature differences**, `10[°C]` is converted as an absolute step (283.15 K offset behavior)—prefer `[K]` in compound units (e.g. `[J/K]`, not `[J/°C]`).
- The parser may reject values whose unit dimension does not match the member (e.g. length where time is expected).

### Extra unit sets (2.7+)

```text
{use_imperial_units}
{use_US_units}
```

for British vs US gallon/quart/pint/fluid ounce.

### User-defined units

```text
{unit cP = 1e-3 [Pa s]}
viscosity = 2.5 [cP]
```

Define derived units from existing ones; use throughout the file after definition. Example pattern for converting GHSV to inlet velocity uses `{unit …}` blocks and `[GHSV/Area]` (manual §3.1.5).

## Known unit symbols

The manual lists prefixable and fixed symbols for length, volume, time, mass, temperature, amount, frequency, force, pressure, energy, power, and electrical quantities. See [_raw/general-input.txt](../_raw/general-input.txt) for the full table from the PDF.
