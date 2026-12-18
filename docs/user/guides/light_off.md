# Light-off

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`light_off.ipynb`](../notebooks/light_off.ipynb)

A **light-off** experiment maps reactant conversion against temperature. Here we run the same packed-bed case as the [PBR guide](pbr.md) at many fixed temperatures, then plot **outlet** conversion versus \(T\).

## Chemistry

Load the packaged CO methanation mechanism (same model as the other guides).

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
import matplotlib.pyplot as plt

plt.style.use("default")

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
```

## Temperature grid

Sweep from 500 K to 1200 K and sample 50 temperatures.

```python
import numpy as np

temps = np.linspace(500.0, 1200.0, 50)
```

## Build one PBR per temperature

Reuse most of the PBR parameters such as geometry, feed, solver, and output settings from the [PBR guide](pbr.md). Only update the inlet temperature, wall temperature, and gas velocity for each sample. The gas velocity has to be modified because, at fixed pressure and cross-section, ideal-gas inlet velocity scales with temperature:

\[
u = u_{\mathrm{ref}}\,\frac{T}{T_{\mathrm{ref}}}
\]

with reference values from the PBR guide (\(T_{\mathrm{ref}} = 673.15\,\mathrm{K}\), \(u_{\mathrm{ref}} = 2\,\mathrm{m\,s^{-1}}\)).

```python
from copy import deepcopy

from detchem.pbr import (
    ChemsurfParams,
    PBR,
    PBRGeometry,
    PBRInitial,
    PBROutputParams,
    PBRParameters,
    PBRProcess,
    PBRSection,
    PBRSolver,
    SurfaceModelParameters,
)

T_ref = 673.15  # K
u_ref = 2.0     # m/s
```

??? example "Full `base_parameters`"

    ```python
    base_parameters = PBRParameters(
        surface_model=SurfaceModelParameters(
            Fcatgeo=20,
            chemsurf=ChemsurfParams(
                hini=1e-10,
                time=1.0,
                aTol=1e-20,
                rTol=1e-4,
            ),
        ),
        geometry=PBRGeometry(
            reactor="cylindrical",
            radius=6.2083e-04,
            sections=[
                PBRSection(
                    length=0.03,
                    wall_temp=T_ref,
                    surf_chem=True,
                    gas_chem=False,
                    particle_geometry="spherical",
                    particle_diameter=3e-4,
                    porosity=0.4,
                    particle_therm_conductivity=0.3,
                    area_to_volume_ratio=6000,
                ),
            ],
        ),
        initial=PBRInitial(
            T=T_ref,
            velocity=u_ref,
            P=1e5,
            molefracs={
                "CO": 0.1,
                "H2": 0.3,
                "AR": "*",
            },
        ),
        process=PBRProcess(
            isothermal=False,
            adiabatic=True,
            mass_transfer=False,
        ),
        solver=PBRSolver(
            h=1e-12,
            atol=1e-8,
            rtol=1e-6,
            IPos=1,
            hmax=1e-4,
        ),
        output=PBROutputParams(
            fileNr=1,
            write_molefractions=True,
            write_massfractions=True,
            write_coverages=True,
        ),
    )
    ```

Define the shared parameters once (expand above), then deep-copy and set \(T\), \(u\), and `wall_temp` for each checkpoint.

```python
drivers = []
for temp in temps:
    parameters = deepcopy(base_parameters)
    parameters["initial"]["T"] = float(temp)
    parameters["initial"]["velocity"] = u_ref * float(temp) / T_ref
    parameters["geometry"]["sections"][0]["wall_temp"] = float(temp)
    drivers.append(
        PBR(
            parameters=parameters,
            species_database=spec_db,
            surface=mech.as_surface_dict(),
        )
    )
```

## Run in parallel

[`run_multiple`](../basics/running_simulations.md) runs all drivers concurrently. Results stay in the same order as `temps` / `drivers`.

```python
from detchem.utils import run_multiple

results = run_multiple(drivers, run_driver_args={"hide_logs": True})
```

## Collect outlet conversion

For each run, take conversion at the bed outlet (last row in `result.output.conversion`). Here we track the reactants CO and H₂.

```python
T_plot = []
XCO_out = []
XH2_out = []

for temp, result in zip(temps, results):
    if result is None or not result.success:
        raise RuntimeError(f"Light-off run failed at T={temp} K: {getattr(result, 'error_message', None)}")
    conv = result.output.conversions
    T_plot.append(float(temp))
    XCO_out.append(float(conv["XCO"][-1]))
    XH2_out.append(float(conv["XH2"][-1]))
```

## Plot the light-off curve

```python
import pandas as pd

df_light_off = pd.DataFrame(
    {
        "T": T_plot,
        "XCO": XCO_out,
        "XH2": XH2_out,
    }
)
light_off_plot = df_light_off.plot(
    x="T",
    y=["XCO", "XH2"],
    xlabel="T / K",
    ylabel="outlet conversion / —",
)
```
![PBR light-off: outlet conversion vs temperature](../assets/guides/light_off/light_off.png){ width="60%" }

## Next

- [PBR guide](pbr.md) — single-temperature axial profiles (`molefracs`, `coverages`, …)
- [PBR conversion](pbr.md#conversion) — molar-flow definition used above
- [Running Simulations](../basics/running_simulations.md) — `.run()` and `run_multiple` options
