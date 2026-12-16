# CSTR guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`cstr.ipynb`](../notebooks/cstr.ipynb)

Short how-to for running DETCHEM$^{\text{CSTR}}$ through the Python API.

## Import

```python
from detchem.cstr import Cstr, CstrParameters, CstrInitial, CstrInlet
```

## Typical workflow

1. Build a `SpeciesDatabase` and surface (or gas) mechanism as needed.
2. Fill a `CstrParameters` dict (`INITIAL`, `INLET`, volume / surface / isothermal options).
3. Construct `Cstr(...)` and call `.run()`.
4. Inspect the returned `CstrResult` (and any written output files).

## Single tank

### Run simulation

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.cstr import (
    Cstr,
    CstrParameters,
    CstrInitial,
    CstrInlet,
    SurfaceModelParameters,
    ChemsurfParams,
)
import matplotlib.pyplot as plt

plt.style.use("default")

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
T = 673.15
feed = {"CO": 0.1, "H2": 0.4, "AR": "*"}

cstr = Cstr(
    parameters=CstrParameters(
        INITIAL=CstrInitial(T=T, MOLEFRAC=feed),
        INLET=CstrInlet(T=T, Vflux=0.01, MOLEFRAC=feed),
        time=20.0,
        **{"p/Pa": 1e5},
        volume=1.0,
        surface=1000.0,
        isothermal=True,
        dt_out=0.05,
        surface_model=SurfaceModelParameters(chemsurf=ChemsurfParams(time=1.0)),
    ),
    species_database=spec_db,
    surface=mech,
)

result = cstr.run()
```

Keys that are not valid Python identifiers (`p/Pa`, `dT/s`, `dT/min`) must be passed via `CstrParameters(**{...})` or unpacking.

Nominal residence time is \(\tau \approx V / \dot{V} = 100\) s. `surface=1000` m² gives an area-to-volume ratio similar to the [Batch guide](batch.md) (`A/m2=1` with `V=0.001`). Output filenames always use file number `001` (`fileNr` is fixed by the driver). Set `isothermal=False` for an adiabatic enthalpy solve instead of constant temperature.

### Outputs

Parsed results are available as a structured array on `result.output.cstr` (`cstr001.plt`: `time`, `T`, mole fractions `X*`, mass fractions `Y*`, plus reactor state and surface coverages when present). The table is pandas-friendly.

#### Mole fractions

```python
import pandas as pd

df = pd.DataFrame(result.output.cstr)
molefrac_plot = df.plot(
    x="time",
    y=[col for col in df.columns if col.startswith("X") and col != "XAR"],
    xlabel="time / s",
    ylabel="mole fraction / —",
)
```
![Gas mole fractions vs time](../assets/guides/cstr/mole_fraction.png){ width="60%" }

## Cascade (tank-in-series)

A CSTR cascade divides the reactor into `nsect` tanks in series: each section is integrated fully, and the outlet of section \(n\) becomes the inlet of section \(n+1\). Equal tanks use `aspect=1`. DETCHEM writes one `cstr***.plt` per section (numbering always starts at 1) plus `cascade.txt` (`num` and `relative position` of the total reactor volume). Use that file to map tank-in-series results onto a plug-flow-style coordinate.

### Run simulation

```python
from detchem.cstr import CstrCascadeParams

cstr_cascade = Cstr(
    parameters=CstrParameters(
        INITIAL=CstrInitial(T=T, MOLEFRAC=feed),
        INLET=CstrInlet(T=T, Vflux=0.01, MOLEFRAC=feed),
        time=20.0,
        **{"p/Pa": 1e5},
        volume=1.0,
        surface=1000.0,
        isothermal=True,
        dt_out=0.05,
        CASCADE=CstrCascadeParams(nsect=10, aspect=1.0),
        surface_model=SurfaceModelParameters(chemsurf=ChemsurfParams(time=1.0)),
    ),
    species_database=spec_db,
    surface=mech,
)

cascade_result = cstr_cascade.run()
```

### Outputs

| Accessor | Content |
| --- | --- |
| `cascade_result.output.section(k)` | Time series for section \(k\) (`cstr{k:03d}.plt`, 1-based) |
| `cascade_result.output.sections` | Dict of all section PLTs keyed by file number |
| `cascade_result.output.cascade` | `cascade.txt` (`num`, `relative position`) |

#### CO and CH4 vs time (sections 1 and 2)

Overlay mole fractions in the first two tanks on one axes:

```python
import pandas as pd

df1 = pd.DataFrame(cascade_result.output.section(1))
df2 = pd.DataFrame(cascade_result.output.section(2))

x = "time"
y = ["XCO", "XCH4"]

ax = df1.plot(x=x,y=y, label=[f"{col_name} (section 1)" for col_name in y])
ax = df2.plot(x=x,y=y, label=[f"{col_name} (section 2)" for col_name in y], ax=ax)

ax.set_xlabel("time / s")
ax.set_ylabel("mole fraction / —")
```
![CO and CH4 mole fractions vs time in cascade sections 1 and 2](../assets/guides/cstr/cascade_mole_fraction_vs_time_s1_s2.png){ width="60%" }

#### Mole fractions vs section at final time

Take the **last** time row of each section’s PLT — the tank composition at `t_end`. A CSTR is well stirred, so that composition equals the instantaneous exit stream at that time; it is not a separate spatial outlet sample.

```python
import pandas as pd

species = ["XCO", "XCH4", "XH2"]
rows = []
for k, arr in sorted(cascade_result.output.sections.items()):
    final_row = arr[-1]
    rows.append({"section": k, **{s: float(final_row[s]) for s in species}})
df_out = pd.DataFrame(rows)
section_plot = df_out.plot(
    x="section",
    y=species,
    xlabel="section / —",
    ylabel="mole fraction / —",
    marker="o",
)
```
![Mole fractions at final time vs cascade section](../assets/guides/cstr/cascade_mole_fraction_vs_section.png){ width="60%" }

## Next

See the [CSTR driver reference](../driver/cstr.md) for parameters, outputs, and API details.
