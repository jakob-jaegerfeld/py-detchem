# Channel guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`channel.ipynb`](../notebooks/channel.ipynb)

Short how-to for running DETCHEM$^{\text{CHANNEL}}$ through the Python API.

## Import

```python
from detchem.channel import Channel, ChannelParameters
```

## Typical workflow

1. Build a `SpeciesDatabase` and mechanisms for gas and surface chemistry as needed.
2. Fill a `ChannelParameters` dict (geometry, inlet, wall, sections, solver, output).
3. Construct `Channel(...)` and call `.run()`.
4. Inspect the returned `ChannelResult` (and any written output files).

## Next

See the [Channel driver reference](../driver/channel.md) for parameters, outputs, and API details.

## Run simulation

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.drivers.Channel import (
    Channel,
    ChannelBasics,
    ChannelInlet,
    ChannelParameters,
    ChannelSection,
    ChannelWall,
    SurfaceModelParameters,
    ChannelSolver,
    ChannelOutputParams
)
from detchem.drivers.Channel.ChannelDriver import ChemsurfParams
import matplotlib.pyplot as plt
plt.style.use('default')

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

temp = 673.15

channel = Channel(
    parameters = ChannelParameters(
        surface_model=SurfaceModelParameters(
            Fcatgeo=40,
            chemsurf=ChemsurfParams(
                hini=1e-8,
                time=0.05,
                aTol=1e-20,
                rTol=1e-4
            ),
        ),
        basics=ChannelBasics(ngrid=30, zmax=0.03, rmax=6.2083e-04),
        inlet=ChannelInlet(
            T0=temp, u0=2, p=1e5,
            molefracs={
             'CO':0.1,
             'H2':0.08,
             'AR':'*',
        }),
        sections=[
            ChannelSection(
                wall=ChannelWall(surfchem=True, adiabatic=True),
            )
        ],
        solver=ChannelSolver(hini=1e-10, hmin=9.721988478121723e-21, hmax=1e-4),
        output=ChannelOutputParams(
            outg=True,
            outs=True,
            outflux=True,
            summary=False,
            file=1,
            copy=False,
            monitor=0,
            molefrac=True,
            minstep=3.2e-5
        ),
    ),
    species_database=spec_db,
    surface=mech.as_surface_dict()
)

result = channel.run()
```

## Outputs

### outflux

Axial species fluxes along the channel (profiles vs axial coordinate `z`). Composition columns follow the `molefrac` setting (mole vs mass fractions).

```python
import pandas as pd

df_outflux = pd.DataFrame(result.output.outflux)
outflux_plot = df_outflux.plot(
    x="z",
    y=[col for col in df_outflux if col.startswith("X") and col != "XAR"],
    xlabel="z / m",
    ylabel="mole fraction / —",
)
```
![Axial mole fractions from outflux](../assets/guides/channel/outflux.png){ width="60%" }

### outs

Surface state along the channel (adsorbate coverages, gas phase mole fractions and temperature vs `z`).

```python
import pandas as pd

df_coverage = pd.DataFrame(result.output.outs)
coverage_plot = df_coverage.plot(
    x="z",
    y=[col for col in df_coverage.columns if col.endswith("-Ni")],
    xlabel="z / m",
    ylabel="coverage / —",
)
```

![Surface coverages along the channel](../assets/guides/channel/outs.png){ width="60%" }

### outg

Gas-phase field inside the channel, resolved in axial (`z`) and radial (`r`) coordinates.

```python
import pandas as pd
import matplotlib.pyplot as plt

df_outg = pd.DataFrame(result.output.outg)

# Mirror points across r = 0 (exclude r == 0 to avoid duplicate centerline points)
df_mirrored = df_outg[df_outg["r"] != 0].copy()
df_mirrored["r"] = -df_mirrored["r"]

# Override df_outg with the mirrored channel
df_outg = pd.concat([df_outg, df_mirrored], ignore_index=True)

fig, ax = plt.subplots(figsize=(10, 2))
cp = ax.tricontourf(df_outg["z"], df_outg["r"], df_outg["XCH4"], levels=30)
fig.colorbar(cp, ax=ax, label="XCH4")
ax.set_xlabel("z / m")
ax.set_ylabel("r / m")
```
![Radial–axial CH4 mole fraction contour](../assets/guides/channel/outg_XCH4.png)

### conversion

Computed from the radially resolved `outg` field. At each axial station, species molar flow is obtained by integrating \((u\,X/T)\,r\) over the radius; conversion is the change relative to the inlet:

\[
X_{\mathrm{conv}}(z) = 1 - \frac{\displaystyle\int (u\,X/T)\,r\,dr\big|_{z}}{\displaystyle\int (u\,X/T)\,r\,dr\big|_{z_{\mathrm{in}}}}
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
![Axial conversion from radially integrated outg](../assets/guides/channel/conversion.png){ width="60%" }

Requires `outg=y`. Species with zero inlet molar flow are reported as `0`.

## Utils

### Thermodynamic equilibrium

`Channel.equil()` samples the channel `outflux` along `z`, runs an [Equil](equil.md) simulation at each position 
(local `T`, inlet `p`, local mole fractions), and returns a structured array with `z` as the first column plus the usual equil fields.
These results can be compared against the channel results to see how far from away from thermodynamic equilibrium a kinetically controlled process might be.

```python
import pandas as pd

# Equil
channel_equil = channel.equil(
    run_driver_args={'hide_logs': True}
)
df_channel_equil = pd.DataFrame(channel_equil)

# Plot thermdoynamic equil. against channel
x = 'z'
y = 'XCH4'
outflux_plot = df_outflux.plot(
    x=x,
    y=[y],
    xlabel="z / m",
    ylabel="mole fraction / —",
)
df_channel_equil.plot(x=x, y=y, label=f'{y} (thermodyn. equil.)', ax=outflux_plot)
```
![Kinetic outflux vs thermodynamic equilibrium for CH4](../assets/guides/channel/equil.png){ width="60%" }

### Sensitivities

#### Axial DRC

`Channel.axial_kinetic_drc()` maps how kinetic degree of rate control of the surface mechanism varies along the channel.

The gas phase conditions at the channel wall are extracted from a channel simulation. For each position the conditions are used to set up a local [`Surfprobe`](surfprobe.md) and evaluate `Surfprobe.kinetic_drc()`. The result is the kinetic DRC of each surface flux (e.g. `rate_CH4`) as a function of axial coordinate `z`.

For the definition of kinetic DRC, see the Surfprobe guide and [doi:10.1021/acscatal.7b00115](https://doi.org/10.1021/acscatal.7b00115).

```python
import pandas as pd

drc = channel.axial_kinetic_drc()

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
![Axial kinetic DRC for CH4 surface flux](../assets/guides/channel/axial_drc_CH4.png){ width="60%" }

#### Axial thermodynamic DRC

`Channel.axial_thermodynamic_drc()` maps thermodynamic degree of rate control along the channel the same way, calling `Surfprobe.thermodynamic_drc()` at each wall position. By default only adsorbates are perturbed (`mode="adsorbates"`); use `mode="all"` to include gas-phase species. Result columns are species names rather than reactions.

For the definition of TDRC, see the Surfprobe guide and [doi:10.1021/acscatal.7b00115](https://doi.org/10.1021/acscatal.7b00115).

```python
import pandas as pd

tdrc = channel.axial_thermodynamic_drc()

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
![Axial kinetic TDRC for CH4 surface flux](../assets/guides/channel/axial_tdrc_CH4.png){ width="60%" }

#### Integrated kinetic DRC

`Channel.integrated_kinetic_drc()` maps kinetic degree of rate control along the channel using the mole-fraction change `Xin − X(z)` from `outflux` as the rate proxy.

Unlike axial DRC (local Surfprobe at frozen wall composition), it **reruns the full channel** for each forward-reaction kinetic perturbation, so gas-phase feedback is included. Observable keys are gas species names (e.g. `"CO"`, `"CH4"`). The return shape matches axial DRC: `{species: {"z": array, reaction_eq: array, ...}}`.

```python
import pandas as pd

drc = channel.integrated_kinetic_drc(run_driver_args={"hide_logs": True})

df_CH4 = pd.DataFrame(drc["CH4"])
df_CH4 = df_CH4.set_index("z")
# Drop inlet region with numerical noise
df_CH4 = df_CH4.loc[df_CH4.index > 0.001]
df_CH4 = df_CH4.loc[:, df_CH4.abs().gt(0.05).any()]
ax = df_CH4.plot(
    xlabel="z / m",
    ylabel="Integrated DRC (CH3 mole fraction)",
)
```
![Integrated kinetic DRC for CH4](../assets/guides/channel/integrated_drc_CO.png){ width="60%" }

#### Axial apparent reaction orders

`Channel.axial_reaction_order(carrier_gas=...)` maps local apparent reaction orders along the channel wall the same way as axial DRC: one channel run, then `Surfprobe.reaction_order()` at each wall station with frozen local composition.

A named **carrier gas** (diluent) is required for mole-fraction exchange at fixed total pressure; it is excluded from the reported species (here `AR` from the inlet). See the [Surfprobe guide](surfprobe.md) for the definition.

```python
import pandas as pd

orders = channel.axial_reaction_order(carrier_gas="AR")

df_CH4 = pd.DataFrame(orders["rate_CH4"])
df_CH4 = df_CH4.set_index("z")
ax = df_CH4.plot(
    xlabel="z / m",
    ylabel="Apparent reaction order (CH4 surface flux)",
)
```
![Axial apparent reaction orders for CH4 surface flux](../assets/guides/channel/axial_reaction_order_CH4.png){ width="60%" }

### Reaction path diagram

`Channel.reaction_path_diagram()` integrates reaction rates of surface reactions along the channel, and builds an element-flux reaction path diagram.
Edge labels are net element fluxes normalized to the largest value (so the strongest path is labeled `1`).

It returns a `graphviz.Digraph`. Show it as notebook cell output, or save a PNG with `.render(...)`:

```python
dot = channel.reaction_path_diagram(element="C")
dot
dot.render(outfile="c_reaction_path_diagram.png", cleanup=True)
```

![Carbon reaction path diagram](../assets/guides/channel/c_reaction_path_diagram.png){ width="30%" }

The same call works for other elements present in the mechanism, for example oxygen and hydrogen:

```python
for element in ["O", "H"]:
    channel.reaction_path_diagram(element=element)
```

![Oxygen reaction path diagram](../assets/guides/channel/o_reaction_path_diagram.png){ width="45%" }
![Hydrogen reaction path diagram](../assets/guides/channel/h_reaction_path_diagram.png){ width="45%" }
