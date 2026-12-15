# DETCHEMCHANNEL output

Output is controlled by `<OUTPUT>`. Except for `summary_out.dat`, output filenames use a three-digit extension from the `file` member (default `1`, e.g. `001`).

## Files

| file | enabled by | notes |
| --- | --- | --- |
| `outgNNN.plt` | `outg=y` | Gas-phase output (example name: `outg001.plt`). |
| `outsNNN.plt` | `outs=y` | Surface output (example name: `outs001.plt`). |
| outflux file | `outflux=y` | Axial species fluxes. |
| `summary_out.dat` | `summary=y` | Summary line(s); fixed name (not numbered like `.plt` copies). |
| `channelNNN.inp` | `copy=y` | Copy of `channel.inp` with the same numeric extension as other outputs. |
| `rates.txt` | — | **Not in the manual.** Written by the current DETCHEMCHANNEL binary; no `<OUTPUT>` member documented. Column layout and enable conditions to be defined later. |

## Undocumented binary output

The shipped DETCHEMCHANNEL binary also creates **`rates.txt`** in the run directory. This file is absent from the official channel manual and from `<OUTPUT>` options in `docs/specs/_raw/channel.txt`. Treat it as an extra artifact until format and semantics are specified.

## Layout and content options (from manual)

- **`title`** (in `<BASICS>`): used in TECPLOT output for gas-phase plots.
- **`molefrac`**: write mole fractions instead of mass fractions in output.
- **`paraviewOut`**: in `outg` files, rename coordinates `z` → `x` and `r` → `y` for ParaView.
- **`Sherwood`**: when `outflux` is enabled, add columns for mass-transfer coefficient and Sherwood number in the outflux file.
- **`minstep`**: minimum integration step size [m] for writing output (default: none).
- **`<TPROFILE>` / `<ISOTHERM>`**: each isothermal run increments the output file number automatically.

## Screen

| `monitor` | behavior |
| --- | --- |
| `0` | No monitoring. |
| `1` | Monitor integration progress. |
| `2` | Extended screen output (e.g. on failed runs). |

For DETCHEMMONOLITH multi-channel runs, monitoring is recommended off.

## Not in extracted raw text

The manual states that output files are described later in chapter 15; the `_raw/channel.txt` extract ends before that section. Column-level layouts for `.plt` / outflux files are not documented here.
