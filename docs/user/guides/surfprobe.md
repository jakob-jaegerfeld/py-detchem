# Surfprobe guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`surfprobe_drc.ipynb`](../notebooks/surfprobe_drc.ipynb)

Short how-to for running DETCHEM$^{\text{SURFPROBE}}$ through the Python API.

## Import

```python
from detchem.surfprobe import Surfprobe, SurfprobeParameters
```

## Typical workflow

1. Build a `SpeciesDatabase` and surface (and gas) mechanisms as needed.
2. Fill a `SurfprobeParameters` dict (surface model, gas composition, output options).
3. Construct `Surfprobe(...)` and call `.run()`.
4. Inspect the returned `SurfprobeResult` (and any written output files).

## Run simulation

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.surfprobe import (
    Surfprobe,
    SurfprobeParameters,
    SurfaceModelParameters,
    ChemsurfParams,
)
import pandas as pd

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

surfprobe = Surfprobe(
    parameters=SurfprobeParameters(
        surface_model=SurfaceModelParameters(
            chemsurf=ChemsurfParams(
                time=10,
            ),
            Fcatgeo=1,
        ),
        p="1.0d05",  # Pa
        molefracs={"CO": 0.5, "H2": 0.5},
        T=673.15,  # K
    ),
    species_database=spec_db,
    surface=mech,
)

result = surfprobe.run()
```

## Outputs

### Coverages

```python 
print(result.output.coverages)
```

```text title="Output"
{'H-Ni': 0.02171054949094622, 'O-Ni': 1.7406464655967066e-05, 'CH4-Ni': 7.133576225927482e-13, 'Ni': 0.00519474551474827, 'H2O-Ni': 5.087902555170025e-08, 'CO2-Ni': 5.631776877055061e-06, 'CO-Ni': 0.5766756722425757, 'OH-Ni': 1.9029168571692238e-07, 'C-Ni': 0.3963912627505532, 'HCO-Ni': 2.5475713116629534e-07, 'CH3-Ni': 3.918734749506496e-06, 'CH2-Ni': 2.6662940221547105e-07, 'CH-Ni': 1.1593472071059738e-08, 'COOH-Ni': 3.894896041145388e-08}
```

### Surface fluxes

```python
print(result.output.surface_fluxes)
```

```text title="Output"
{'rate_CH4': 0.00012175332, 'rate_O2': 0.0, 'rate_CO': -0.00020313161, 'rate_CO2': 8.1378368e-05, 'rate_H2': -0.00028388158, 'rate_H2O': 4.0374948e-05, 'rate_AR': 0.0, 'rate_N2': 0.0}
```

## Degree of rate control (DRC)

The degree of rate control (DRC) of reaction pairs of the surface mechanism can be calculated by calling `Surfprobe.kinetic_drc()`.
Similarly the thermodynamic degree of rate control (TDRC) is available via `Surfprobe.thermodynamic_drc()`, with `mode="adsorbates"` (default) or `mode="all"` which will also perturb the thermodynamic parameters of gas phase species.
For detailed explanations of the DRC and TDRC, refer to the original publication ([doi:10.1021/acscatal.7b00115](https://doi.org/10.1021/acscatal.7b00115)).

```python
drc_matrix = surfprobe.kinetic_drc(run_driver_args={"hide_logs": True})
df_drc = pd.DataFrame(drc_matrix)

tdrc_matrix = surfprobe.thermodynamic_drc(run_driver_args={"hide_logs": True})
df_tdrc = pd.DataFrame(tdrc_matrix)

df_drc.head(), df_tdrc.head()
```

## Apparent reaction orders

Apparent reaction orders toward gas-phase species are available via `Surfprobe.reaction_order(carrier_gas=...)`.

Each positive target mole fraction is scaled by a small relative factor (default `1.01`) while a named **carrier gas** (diluent) absorbs the opposite change at fixed total pressure, approximating

\[
n_i = \partial \ln r^{+} / \partial \ln p_i
\]

at fixed temperature and other reactive partial pressures. The carrier gas itself is excluded; species with zero mole fraction are not perturbed and appear as `nan` in the result. Set a richer mixture (including a diluent) for the order calculation:

```python
surfprobe.parameters["molefracs"] = {
    "CO": 0.20,
    "H2": 0.40,
    "CH4": 0.05,
    "H2O": 0.05,
    "CO2": 0.05,
    "AR": 0.25,
}

orders = surfprobe.reaction_order(
    carrier_gas="AR",
    run_driver_args={"hide_logs": True},
)
df_orders = pd.DataFrame(orders)
df_orders.head()
```

```text title="Output"
     rate_CH4  rate_O2   rate_CO  rate_CO2   rate_H2  rate_H2O  rate_AR  rate_N2  
CO  -0.586580      NaN -0.418764 -0.107182 -0.691481 -1.146186      NaN      NaN
H2   0.917540      NaN  0.755393  0.454339  1.018894  1.458232      NaN      NaN
CH4 -0.000049      NaN -0.000049 -0.000043 -0.000050 -0.000053      NaN      NaN
H2O -0.037936      NaN  0.025116  0.142185 -0.077349 -0.248192      NaN      NaN
CO2 -0.004990      NaN -0.013433 -0.029101  0.000285  0.023154      NaN      NaN
```

### Parameter sweeps

To calculate the (T)DRC at different conditions, create a new `Surfprobe` for each set of parameters (here temperature) and gather the results.

```python
import numpy as np
from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
plt.style.use('default')

# Vary with temperature
temperatures = np.linspace(573.15, 1273.15, 20)

base_parameters = SurfprobeParameters(
    surface_model=SurfaceModelParameters(
        chemsurf=ChemsurfParams(
            time=10,
        ),
        Fcatgeo=1,
    ),
    p="1.0d05",  # Pa
    molefracs={"CO": 0.5, "H2": 0.5},
    T=673.15,  # K, overwritten in the loop
)

rate_CH4_by_T = {}
# Create a new Surfprobe for every temperature and gather DRC(rate_CH4).
for T in temperatures:
    parameters = deepcopy(base_parameters)
    parameters["T"] = T
    surfprobe = Surfprobe(
        parameters=parameters,
        species_database=spec_db,
        surface=mech,
    )
    rate_CH4_by_T[T] = surfprobe.kinetic_drc(run_driver_args={"hide_logs": True})["rate_CH4"]
    surfprobe.cleanup()

df = pd.DataFrame(rate_CH4_by_T).T  # index = T, columns = reactions
# Keep reactions with |DRC| > 0.1 somewhere in the sweep
df = df.loc[:, (df.abs() > 0.1).any(axis=0)]

ax = df.plot(xlabel="T / K", ylabel="DRC (rate_CH4)")
plt.show()

# ... same for tdrc
```

![Kinetic DRC of rate_CH4 versus temperature](../assets/guides/surfprobe/drc_rate_CH4_vs_T.png){ width="49%" }
![Themodynamic DRC of rate_CH4 versus temperature](../assets/guides/surfprobe/tdrc_rate_CH4_vs_T.png){ width="49%" }

## Next

See the [Surfprobe driver reference](../driver/surfprobe.md) for parameters, outputs, and API details.
