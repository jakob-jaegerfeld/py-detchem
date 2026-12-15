# DETCHEMEQUIL output

## Files

| file | enabled by | notes |
| --- | --- | --- |
| `equil.plt` | always (successful run) | TECPLOT format; **recreated each run** (not appended). Useful for plotting multi-temperature sweeps. Also easy to import into spreadsheet tools. |

Supporting inputs (`thermdata`, `moldata`) are not output artifacts; they are required at run time (see [INPUT.md](./INPUT.md)).

## `equil.plt` layout (from manual)

Variables listed in the file:

- Initial temperature
- Equilibrium pressure, volume, temperature, entropy, enthalpy, free enthalpy (G)
- Amount of each species
- Species mole fractions, **separately for gas and condensed phase**

TECPLOT loads the file as a line graph by default.

## Screen output

After a successful run, the console includes (in order):

1. **Banner** — program name, author, version, date.
2. **Species list** — each species with parsed atomic composition (sanity check that `thermdata` was read correctly).
3. **Initial conditions** — `p`, `V`, `Vg`, `Vc`, `T`, `S`, `H`, `G`, then gas-phase **moles** and **mole frac** per species; condensed-phase amounts; **hypothetical reactions** (one set).
4. **Thermodynamic equilibrium** — same thermodynamic variables at equilibrium, then gas-phase moles and mole fractions, then condensed phase.

Condensed-phase lines in the sample output may show `NaN` for mole fraction when the amount is zero.

## Not in extracted raw text

The `_raw/equil.txt` extract does not give column order or TECPLOT zone/variable names for `equil.plt`. Only the variable list above is documented.
