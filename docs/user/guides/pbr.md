# PBR guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`pbr.ipynb`](../notebooks/pbr.ipynb)

Short how-to for running DETCHEM$^{\text{PBR}}$ through the Python API.

## Import

```python
from detchem.pbr import PBR, PBRParameters
```

## Typical workflow

1. Build a `SpeciesDatabase` and mechanisms for gas and surface chemistry as needed.
2. Fill a `PBRParameters` dict (geometry, process, initial conditions, sections, solver, output).
3. Construct `PBR(...)` and call `.run()`.
4. Inspect the returned `PBRResult` (and any written output files).

## Next

See the [PBR driver reference](../driver/pbr.md) for parameters, outputs, and API details.

## Run simulation

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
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
import matplotlib.pyplot as plt
plt.style.use('default')

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

temp = 673.15

pbr = PBR(
    parameters=PBRParameters(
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
            T=temp,
            velocity=2,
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
    ),
    species_database=spec_db,
    surface=mech.as_surface_dict(),
)

result = pbr.run()
```

## Outputs

### molefracs

Axial gas mole fractions along the packed bed (profiles vs axial coordinate `z`).

```python
import pandas as pd

df_molefracs = pd.DataFrame(result.output.molefracs)
molefracs_plot = df_molefracs.plot(
    x="z",
    y=[col for col in df_molefracs if col.startswith("X") and col != "XAR"],
    xlabel="z / m",
    ylabel="mole fraction / —",
)
```
![Axial mole fractions](../assets/guides/pbr/molefracs.png){ width="60%" }

### coverages

Surface coverages along the bed (adsorbate coverages vs `z`).

```python
import pandas as pd

df_coverage = pd.DataFrame(result.output.coverages)
coverage_plot = df_coverage.plot(
    x="z",
    y=[col for col in df_coverage.columns if col.endswith("-Ni")],
    xlabel="z / m",
    ylabel="coverage / —",
)
```

![Surface coverages along the bed](../assets/guides/pbr/coverages.png){ width="60%" }

### conversion

Computed from `molefracs` using species molar flow \(\dot n = \mathtt{fdot}\cdot X\) (no radial integral; PBR is 1D):

\[
X_{\mathrm{conv}}(z) = 1 - \frac{\mathtt{fdot}(z)\,X(z)}{\mathtt{fdot}(z_{\mathrm{in}})\,X(z_{\mathrm{in}})}
\]

```python
import pandas as pd

df_conversion = pd.DataFrame(result.output.conversions)
conversion_plot = df_conversion.plot(
    x="z",
    y=[col for col in df_conversion if col.startswith("X") and col != "XAR"],
    xlabel="z / m",
    ylabel="conversion / —",
)
```
![Axial conversion from molar flow](../assets/guides/pbr/conversion.png){ width="60%" }

Requires `write_molefractions=y` so `PBR-molefracs` (with `fdot` and `X*`) is available. Species with zero inlet molar flow are reported as `0`.

### Other outputs

Additional Tecplot profiles load the same way via `result.output.<name>` when the matching `PBROutputParams` write flag is enabled:

| Property | File (`fileNr=1`) | Enabled by | Contents |
| --- | --- | --- | --- |
| `massfracs` | `PBR-massfracs00001.plt` | `write_massfractions` | Axial mass-fraction profiles |
| `concentrations` | `PBR-concentrations00001.plt` | `write_concentrations` | Axial concentration profiles |
| `transfer_coeff` | `PBR-transfer-coeff00001.plt` | `write_transfer_coeff` | Heat/mass transfer coefficients |
| `flow_number` | `PBR-flow-number00001.plt` | `write_flow_number` | Flow-number / dimensionless profiles |


## Utils

### Thermodynamic equilibrium

`PBR.equil()` samples the bed `molefracs` along `z`, runs an [Equil](equil.md) simulation at each position
(local `T_gas`, local `P`, local mole fractions), and returns a structured array with `z` as the first column plus the usual equil fields.
These results can be compared against the PBR results to see how far from thermodynamic equilibrium a kinetically controlled process might be.

```python
import pandas as pd

# Equil
pbr_equil = pbr.equil(
    run_driver_args={'hide_logs': True}
)
df_pbr_equil = pd.DataFrame(pbr_equil)

# Plot thermodynamic equil. against PBR
x = 'z'
y = 'XCH4'
molefracs_plot = df_molefracs.plot(
    x=x,
    y=[y],
    xlabel="z / m",
    ylabel="mole fraction / —",
)
df_pbr_equil.plot(x=x, y=y, label=f'{y} (thermodyn. equil.)', ax=molefracs_plot)
```
![Kinetic molefracs vs thermodynamic equilibrium for CH4](../assets/guides/pbr/equil.png){ width="60%" }

### Sensitivities

#### Axial DRC

`PBR.axial_kinetic_drc()` maps how kinetic degree of rate control of the surface mechanism varies along the bed.

The local gas-phase conditions are taken from the 1D `molefracs` profile. For each axial position the conditions are used to set up a local [`Surfprobe`](surfprobe.md) and evaluate `Surfprobe.kinetic_drc()`. The result is the kinetic DRC of each surface flux (e.g. `rate_CH4`) as a function of axial coordinate `z`.

For the definition of kinetic DRC, see the Surfprobe guide and [doi:10.1021/acscatal.7b00115](https://doi.org/10.1021/acscatal.7b00115).

```python
import pandas as pd

drc = pbr.axial_kinetic_drc()

# Plot against axial coordinate
df_CH4 = pd.DataFrame(drc["rate_CH4"])
# Filter for reactions with an absolute drc above 0.05
df_CH4 = df_CH4.set_index("z")
df_CH4 = df_CH4.loc[:, df_CH4.abs().gt(0.05).any()]
ax = df_CH4.plot(
    xlabel="z / m",
    ylabel="DRC (CH4 surface flux)",
)
```
![Axial kinetic DRC for CH4 surface flux](../assets/guides/pbr/axial_drc_CH4.png){ width="60%" }

#### Axial thermodynamic DRC

`PBR.axial_thermodynamic_drc()` maps thermodynamic degree of rate control along the bed the same way, calling `Surfprobe.thermodynamic_drc()` at each axial position. By default only adsorbates are perturbed (`mode="adsorbates"`); use `mode="all"` to include gas-phase species. Result columns are species names rather than reactions.

For the definition of TDRC, see the Surfprobe guide and [doi:10.1021/acscatal.7b00115](https://doi.org/10.1021/acscatal.7b00115).

```python
import pandas as pd

tdrc = pbr.axial_thermodynamic_drc()

# Plot against axial coordinate
df_CH4 = pd.DataFrame(tdrc["rate_CH4"])
# Filter for species with an absolute tdrc above 0.05
df_CH4 = df_CH4.set_index("z")
df_CH4 = df_CH4.loc[:, df_CH4.abs().gt(0.05).any()]
ax = df_CH4.plot(
    xlabel="z / m",
    ylabel="TDRC (CH4 surface flux)",
)
```
![Axial thermodynamic DRC for CH4 surface flux](../assets/guides/pbr/axial_tdrc_CH4.png){ width="60%" }

#### Axial apparent reaction orders

`PBR.axial_reaction_order(carrier_gas=...)` maps local apparent reaction orders along the bed the same way as axial DRC: one PBR run, then `Surfprobe.reaction_order()` at each axial station with frozen local composition from the 1D `molefracs` profile.

A named **carrier gas** (diluent) is required for mole-fraction exchange at fixed total pressure; it is excluded from the reported species (here `AR` from the inlet). See the [Surfprobe guide](surfprobe.md) for the definition.

```python
import pandas as pd

orders = pbr.axial_reaction_order(carrier_gas="AR")

df_CH4 = pd.DataFrame(orders["rate_CH4"])
df_CH4 = df_CH4.set_index("z")
ax = df_CH4.plot(
    xlabel="z / m",
    ylabel="Apparent reaction order (CH4 surface flux)",
)
```
![Axial apparent reaction orders for CH4 surface flux](../assets/guides/pbr/axial_reaction_order_CH4.png){ width="60%" }

## Next

For a temperature sweep and light-off curve with PBR, see [Light-off](light_off.md).
