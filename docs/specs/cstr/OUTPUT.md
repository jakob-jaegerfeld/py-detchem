# DETCHEMCSTR output

Output file numbering comes from `fileNr` (default `1`). Without `<CASCADE>`, DETCHEMCSTR writes a single Tecplot series. With cascade, one `.plt` is written per section (each series starts at file number 1) plus `cascade.txt`.

## Files

| file | enabled by | notes |
| --- | --- | --- |
| `cstr***.plt` | always | Time series; `***` from `fileNr` (e.g. `cstr001.plt`). Cascade: one file per section, numbering restarts at 1. |
| `cascade.txt` | `<CASCADE>` present | Section index and cumulative volume fraction of the reactor (tank-in-series → plug-flow mapping). |

## Layout and content (`cstr***.plt`)

- **Format**: TECPLOT; line plots in TECPLOT; importable into spreadsheets (e.g. Excel).
- **Variables**: `time`, `temperature`, species mole fractions (prefixed with `X`), species mass fractions (prefixed with `Y`).
- **`dt_out`**: minimum time step [s] for writing output; default none (write every integration step).

## `cascade.txt`

Written when `<CASCADE>` is used. Lists sections and their cumulative volume fraction of the total reactor volume. Use this file to map tank-in-series results onto a plug-flow axial coordinate.

## Screen

Integration progress is printed as two columns: **time** [s] and **temperature** [K] (under the DETCHEM CSTR banner).

Run ends with `Cstr finished successfully` (manual wording: `CSTR finished successfully`).
