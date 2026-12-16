# Batch guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`batch.ipynb`](../notebooks/batch.ipynb)

Short how-to for running DETCHEM$^{\text{BATCH}}$ through the Python API.

## Import

```python
from detchem.batch import Batch, BatchParameters
```

## Typical workflow

1. Build a `SpeciesDatabase` and surface (or gas) mechanism as needed.
2. Fill a `BatchParameters` dict (initial composition, volume/pressure and temperature profiles, output options).
3. Construct `Batch(...)` and call `.run()`.
4. Inspect the returned `BatchResult` (and any written output files).

## Run simulation

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.batch import Batch, BatchParameters
import matplotlib.pyplot as plt
plt.style.use('default')

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

batch = Batch(
    parameters=BatchParameters(
        **{
            "time": 10.0,
            "p/Pa": 1e5,
            "A/m2": 1.0,
            "MOLEFRAC": {"CO": 0.1, "H2": 0.4, "AR": "*"},
            "V_PROFILE": [[0.0, 0.001]],
            "T_PROFILE": [[0.0, 673.15]],
        }
    ),
    species_database=spec_db,
    surface=mech,
)

result = batch.run()
```

Keys that are not valid Python identifiers (`p/Pa`, `V/m3`, `A/m2`) must be passed via `BatchParameters(**{...})`.

When `OUTPUT` is omitted, the driver enables all quantity files (`mole`, `concentration`, `mole_fraction`, `mass_fraction`). Optional `dt_out` sets a minimum write interval; omit it to write every integration step. Output filenames always use file number `001`.

## Outputs

Parsed results are available as structured arrays on `result.output` (`moles`, `concentrations`, `mole_fractions`, `mass_fractions`, plus derived `conversions`). All are pandas-friendly.

### mole_fractions

Gas-phase mole fractions and surface coverages versus time (`batch_x_001.plt`).

```python
import pandas as pd

df_x = pd.DataFrame(result.output.mole_fractions)
molefrac_plot = df_x.plot(
    x="time",
    y=[col for col in df_x.columns if col.startswith("x") and col != "xAR"],
    xlabel="time / s",
    ylabel="mole fraction / —",
)
```
![Gas mole fractions vs time](../assets/guides/batch/mole_fraction.png){ width="60%" }

### Surface coverages

Coverages are stored in the same mole-fraction (and mass-fraction) tables as `cov*` columns.

```python
import pandas as pd

df_x = pd.DataFrame(result.output.mole_fractions)
coverage_plot = df_x.plot(
    x="time",
    y=[col for col in df_x.columns if col.startswith("cov")],
    xlabel="time / s",
    ylabel="coverage / —",
)
```
![Surface coverages vs time](../assets/guides/batch/coverages.png){ width="60%" }

### moles

Species amounts (mol) versus time (`batch_n_001.plt`; enabled by default).

```python
import pandas as pd

df_n = pd.DataFrame(result.output.moles)
mole_plot = df_n.plot(
    x="time",
    y=[col for col in df_n.columns if col.startswith("n") and col not in ("nAR", "nN2")],
    xlabel="time / s",
    ylabel="amount / mol",
)
```
![Species amounts vs time](../assets/guides/batch/mole.png){ width="60%" }

### conversions

Gas-phase conversion from absolute moles in `moles` (`batch_n`). Gas species are taken from the `x*` columns in `mole_fractions` (`batch_x`); surface `cov*` species are excluded:

\[
X_{\mathrm{conv}}(t) = 1 - \frac{n(t)}{n(t_0)}
\]

```python
import pandas as pd

df_conversion = pd.DataFrame(result.output.conversions)
conversion_plot = df_conversion.plot(
    x="time",
    y=[col for col in df_conversion.columns if col not in ("time", "AR", "N2")],
    xlabel="time / s",
    ylabel="conversion / —",
)
```
![Species conversion vs time](../assets/guides/batch/conversion.png){ width="60%" }

Requires `mole=y` and `mole_fraction=y` in `<OUTPUT>`. Result columns are bare gas names (e.g. `CO`). Species with zero initial moles are reported as `0`.

## Utils

### Thermodynamic equilibrium

`Batch.equil()` samples `mole_fractions` along `time` and runs an [Equil](equil.md) simulation for each samples time with the conditions (temperature, pressure, mole fractions) present at that time.
The `.equil()` function returns a structured array with `time` as the first column plus the usual equil fields.
The constraints for the Equil simulation are inferred from the type of Batch simulation

| Batch mode | Equil `const` |
| --- | --- |
| `V_PROFILE` + `T_PROFILE` | `V`, `T` |
| `P_PROFILE` + `T_PROFILE` | `p`, `T` |
| `V_PROFILE` + `CONST_QUANTITY` | `H`, `V` |
| `P_PROFILE` + `CONST_QUANTITY` | `H`, `p` |

Local `T`, `p` / `V`, and mole fractions come from each sampled row (`T` is the Equil initial temperature when holding `H`). Batch `const_quantity` `H` or `Q` both map to Equil `H`.
These results can be compared against the regular Batch results to see how far from thermodynamic equilibrium a kinetically controlled process might be.

```python
import pandas as pd

batch_equil = batch.equil(
    run_driver_args={"hide_logs": True}
)
df_batch_equil = pd.DataFrame(batch_equil)

x = "time"
y = "XCO"
molefracs_plot = df_x.plot(
    x=x,
    y=["xCO"],
    xlabel="time / s",
    ylabel="mole fraction / —",
)
df_batch_equil.plot(x=x, y=y, label=f"{y} (thermodyn. equil.)", ax=molefracs_plot)
```
![Kinetic mole fractions vs thermodynamic equilibrium for CO](../assets/guides/batch/equil.png){ width="60%" }

## Next

See the [Batch driver reference](../driver/batch.md) for parameters, outputs, and API details.
