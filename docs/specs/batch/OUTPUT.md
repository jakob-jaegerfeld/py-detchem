# DETCHEMBATCH output

Output is controlled by `<OUTPUT>`. The numeric suffix `***` in filenames comes from `fileNr` (default `1`).

## Files

| file | enabled by | notes |
| --- | --- | --- |
| `batch_n***.plt` | `mole=y` (default) | Mole numbers; species variables prefixed with `n`. |
| `batch_c***.plt` | `concentration=y` | Concentrations; species variables prefixed with `c`. |
| `batch_x***.plt` | `mole_fraction=y` | Gas-phase mole fractions (`x` prefix); surface species as coverages (`cov` prefix). |
| `batch_y***.plt` | `mass_fraction=y` | Gas-phase mass fractions (`y` prefix); surface species as coverages (`cov` prefix). |
| `batch_sens_abs***.txt` | `absolute sensitivity=y` in `<SENSITIVITY>` | Absolute sensitivity coefficients (eq. 8.6); DAESOL + sensitivity setup. |
| `batch_sens_rel***.txt` | `relative sensitivity=y` in `<SENSITIVITY>` | Relative sensitivity coefficients (eq. 8.7). |

The options section also names sensitivity outputs as `batch sens abs ***.plt` and `batch sens rel ***.plt`; section 8.3.3 describes the sensitivity files as `batch sens abs***.txt` and `batch sens rel***.txt`.

By default only `batch_n***.plt` is written (`mole=y`, other quantity flags default to `n`).

## Layout and content (`.plt`)

- **Format**: TECPLOT; line plots in TECPLOT; importable into spreadsheets (e.g. Excel).
- **Common variables**: `time`, `pressure`, `volume`, `temperature`, plus species data in the form selected by `<OUTPUT>`.
- **Species naming**: `n` (moles), `c` (concentrations), `x` (mole fractions, gas only), `y` (mass fractions, gas only), `cov` (coverages on surface species in `batch_x` / `batch_y` files).
- **`dt_out`**: minimum time step [s] for writing output; default none (write every integration step).

## Sensitivity file layout (`batch_sens_*.txt`)

Both absolute and relative sensitivity files share a similar structure:

1. **First line**: identifies sensitivity type — one of  
   `SENS_ij=d(N_i)/d(P_j)` (absolute, when `d(n i)/d(lnp j)=n`),  
   `SENS_ij=d(N_i)/d(lnP_j)` (when `d(n i)/d(lnp j)=y`, absolute file),  
   `SENS_ij=d(lnN_i)/d(lnP_j)` (relative file).
2. **`<VARIABLES>`**: names of quantities analyzed (species concentrations, and possibly `P`, `V`, `T`).
3. **`<REACTIONS>`**: reactions and parameters (or ln parameters) used in the analysis; reaction kind (gas/surface; Arrhenius, Troe, global, sticking, etc.).
4. **`<SENSITIVITY VALUES>`**: sensitivity values over integration time.
5. **`batch_sens_abs***.txt` only**: **`<SOLUTION MAX VALUES>`** — maxima of all variables over the run.

## Screen

| `monitor` | behavior |
| --- | --- |
| `0` | No time output on screen (default). |
| `1` | Integration progress; column of **time** [s] (e.g. under LIMEX banner). |

Run ends with messages such as `BATCH finished!` and DETCHEM copyright / www.detchem.com.
