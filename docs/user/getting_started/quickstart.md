# Quickstart

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`quickstart.ipynb`](../notebooks/quickstart.ipynb)

## Prerequisites

Install the package and link DETCHEM binaries (and activate a license if needed) as described under [Installation](installation.md). The examples below assume that setup is already done.

## What is a driver?

A **driver** is the Python wrapper around one DETCHEM binary (Batch, PBR, Channel, Equil, Surfprobe, …). You give it:

1. a [`SpeciesDatabase`](../basics/species_database.md) (thermochemistry),
2. optionally a [`SurfaceMechanism`](../basics/surface_mechanism.md) (surface kinetics),
3. simulation `parameters` for that binary, such as reactor geometry and inlet conditions, which match the detchem parameters 1:1

With the instantiated driver, call `.run()`. The driver writes DETCHEM input files, executes the binary, and returns a structured result.


## Load a packaged mechanism
For this example we will use a microkinetic model for CO methanation over nickel, which is already provided by `py-detchem`.
We import the `SurfaceMechanism` class and call `.load()` which accesses the prepackaged mechanism. In this case the methanation mechanism can be loaded via `"CO_Methanation_over_Ni"` (see [Packaged Mechanisms](../utils/packaged_mechanisms.md) for catalog ID).
```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
```
The [SurfaceMechanism](../basics/surface_mechanism.md) describes the surface kinetics. There always is a [SpeciesDatabase](../basics/species_database.md) attached, which describes the thermochemistry of the different species.

## Run your first simulation: Batch
Now that we have access to out mechanism we can run our first reactor model. [DETCHEM$^{\text{BATCH}}$](../guides/batch.md) integrates a **zero-dimensional** (well-mixed) reactor in **time**.
Gas composition evolves under a prescribed volume or pressure profile and a temperature profile (or adiabatic / isenthalpic const-quantity modes). With a surface mechanism attached, catalytic chemistry will proceed through the geometric surface area `A/m2`.

A minimal isothermal, constant-volume case:

```python
from detchem.batch import Batch, BatchParameters
import matplotlib.pyplot as plt

plt.style.use("default")

batch = Batch(
    parameters=BatchParameters(
        **{
            "time": 10.0,
            "p/Pa": 1e5,
            "A/m2": 1.0,
            "MOLEFRAC": {"CO": 0.1, "H2": 0.4, "AR": "*"},
            "V_PROFILE": [[0.001, 0.001]],
            "T_PROFILE": [[0.0, 673.15]],
        }
    ),
    species_database=spec_db,
    surface=mech,
)

```

We have just created our first Driver instance. To execute the simulation you can always just call the `.run()` function on the driver. 
```python
batch_result = batch.run()
```
After the simulation finished, first check if the simulation ran successfully:
```python
print(batch_result.success) # True
```
Now that we know that the simulation was successful, we can investigate the different outputs provided by the driver.
Each driver exposes several outputs as structured arrays (numpy). 
For Batch these are `moles`, `concentrations`, `mole_fractions`, and `mass_fractions`. The `mole_fractions` table holds gas-phase mole fractions and surface coverages versus time.

```python
mole_fractions = batch_result.output.mole_fractions 
```

All py-detchem outputs are pandas.DataFrame compatible. This lets you inspect final values and plot trajectories with a few lines of code:

```python
import pandas as pd

df_x = pd.DataFrame(batch_result.output.mole_fractions)
print(df_x.iloc[-1][["time", "xCO", "xCH4", "xH2"]].to_dict())

df_x.plot(
    x="time",
    y=[col for col in df_x.columns if col.startswith("x") and col != "xAR"],
    xlabel="time / s",
    ylabel="mole fraction / —",
)
```

![Gas mole fractions vs time](../assets/getting_started/quickstart/batch_mole_fraction.png){ width="60%" }

For full Batch outputs and API details see the [Batch guide](../guides/batch.md).

## Richer case: PBR

Let's move on to a more complex example. A packed bed reactor with catalytic surface chemistry: the usual setup for catalytic tests and microkinetic modeling.
The goal is to understand the kinetic behavior of the Ni methanation mechanism in this packed-bed reactor, then change its catalytic activity by editing the mechanism.

DETCHEM$^{\text{PBR}}$ models an **axial packed-bed reactor**. You specify geometry (reactor type, radius, one or more sections with porosity and area-to-volume ratio), process flags (isothermal / adiabatic, mass transfer), inlet state, solver tolerances, and optional surface chemistry. Results are profiles along the bed coordinate `z`.
Once again: for a detailed documentation of the reactor parameters, refer to the DETCHEM manual, as the py-detchem parameters match the DETCHEM input 1:1.

The setup below is an adiabatic cylindrical bed with the Ni methanation mechanism from above and a CO/H$_2$/AR feed.

```python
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

temp = 673.15

pbr_parameters = PBRParameters(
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
)

pbr = PBR(
    parameters=pbr_parameters,
    species_database=spec_db,
    surface=mech.as_surface_dict(),
)

pbr_result = pbr.run()
assert pbr_result.success, pbr_result.error_message
```

First, let's look at the evolution of the gas-phase composition and the temperature within the catalyst bed (mole fractions on the left axis, gas temperature on the right):

```python
import pandas as pd

df_molefracs = pd.DataFrame(pbr_result.output.molefracs)
x_cols = [col for col in df_molefracs.columns if col.startswith("X") and col != "XAR"]

ax = df_molefracs.plot(
    x="z",
    y=x_cols,
    xlabel="z / m",
    ylabel="mole fraction / —",
)
ax2 = ax.twinx()
df_molefracs.plot(x="z", y="T_gas", ax=ax2, color="k", style="--", legend=True)
ax2.set_ylabel("T / K")
```

![PBR mole fractions vs z](../assets/getting_started/quickstart/pbr_molefracs.png){ width="60%" }

Close to the inlet of the reactor, CO and H$_2$ are consumed while CH$_4$ forms. However, the conversion slows down drastically toward the middle of the reactor. Because the bed is adiabatic, the exothermic reaction raises `T_gas` along `z`.

Next, the surface coverages along the bed:

```python
df_coverages = pd.DataFrame(pbr_result.output.coverages)
df_coverages.plot(
    x="z",
    y=[col for col in df_coverages.columns if col.endswith("-Ni")],
    xlabel="z / m",
    ylabel="coverage / —",
)
```

![PBR coverages vs z](../assets/getting_started/quickstart/pbr_coverages.png){ width="60%" }

`CO-Ni` and `C-Ni` dominate the surface. Their coverages fall along `z`, mainly because the rising bed temperature reduces how strongly these species adsorb, not only because gas-phase CO is consumed.

The slowdown is the bed approaching local thermodynamic equilibrium. Higher temperature also shifts that equilibrium back toward CO and H$_2$, so less CH$_4$ is favored downstream. Check both effects with `pbr.equil()`:

```python
pbr_equil = pbr.equil(run_driver_args={"hide_logs": True})
df_pbr_equil = pd.DataFrame(pbr_equil)

molefracs_plot = df_molefracs.plot(
    x="z",
    y=["XCH4"],
    xlabel="z / m",
    ylabel="mole fraction / —",
)
df_pbr_equil.plot(
    x="z",
    y="XCH4",
    label="XCH4 (thermodyn. equil.)",
    ax=molefracs_plot,
)
```

![Kinetic vs thermodynamic XCH4](../assets/getting_started/quickstart/pbr_equil_XCH4.png){ width="60%" }

The CH$_4$ concentration in the packed bed rises and moves closer to the local equilibrium along `z`, while the equilibrium CH$_4$ concentration itself falls as `T_gas` increases. Together, both the formation of methane and the change in thermodynamic equilibrium reduce the overall reaction rate.

To see which adsorbates matter most for the CH$_4$ rate, use thermodynamic degree of rate control:

```python
tdrc = pbr.axial_thermodynamic_drc(run_driver_args={"hide_logs": True})

df_tdrc = pd.DataFrame(tdrc["rate_CH4"]).set_index("z")
df_tdrc = df_tdrc.loc[:, df_tdrc.abs().gt(0.05).any()]
df_tdrc.plot(
    xlabel="z / m",
    ylabel="TDRC (CH4 surface flux)",
)
```

![Axial TDRC for CH4](../assets/getting_started/quickstart/pbr_tdrc_CH4.png){ width="60%" }

`CO-Ni` has the largest |TDRC|. Kinetic DRC instead highlights CHₓ hydrogenation steps — see the [PBR guide](../guides/pbr.md) for that analysis.

## Modify thermo and compare on PBR

Because TDRC points to `CO-Ni`, we next change its formation enthalpy. The general recipe is under [SurfaceMechanism](../basics/surface_mechanism.md).

First, separate all reactions into forward and reverse pairs. Use a deep copy so the original mechanism stays unchanged:

```python
from copy import deepcopy

mech_mod = deepcopy(mech)
_, rev_reactions = mech_mod.separate_fwd_and_rev_reactions()
```

Next, raise the formation enthalpy of the `CO-Ni` adsorbate by 1 kJ/mol:

```python
sp_co = mech_mod.species_database.get_species("CO-Ni")
T_ref = 298.15
sp_co.update_hf(sp_co.get_hf(T_ref) + 1_000.0, T_ref)  # +1 kJ/mol
```

Editing thermo alone does not change the rate parameters. Loop over reverse reactions that consume `CO-Ni` and call `recompute_arrhenius_via_regression()` so (1) the mechanism stays thermodynamically consistent and (2) the reverse barriers update with the new enthalpy:

```python
for rev in rev_reactions:
    if "CO-Ni" in rev.stoichiometry and rev.stoichiometry["CO-Ni"] < 0:
        rev.recompute_arrhenius_via_regression()
```

Finally, run the packed-bed again with the modified mechanism:

```python
pbr_mod = PBR(
    parameters=pbr_parameters,
    species_database=mech_mod.species_database,
    surface=mech_mod.as_surface_dict(),
)

pbr_result_mod = pbr_mod.run()
assert pbr_result_mod.success, pbr_result_mod.error_message
```

Compare axial `XCO` and `XCH4` for the original and modified mechanisms:

```python
import matplotlib.pyplot as plt

df_base = pd.DataFrame(pbr_result.output.molefracs)
df_mod = pd.DataFrame(pbr_result_mod.output.molefracs)

fig, ax = plt.subplots()
ax.plot(df_base["z"], df_base["XCO"], label="XCO (original)")
ax.plot(df_base["z"], df_base["XCH4"], label="XCH4 (original)")
ax.plot(df_mod["z"], df_mod["XCO"], "--", label="XCO (CO-Ni +1 kJ/mol)")
ax.plot(df_mod["z"], df_mod["XCH4"], "--", label="XCH4 (CO-Ni +1 kJ/mol)")
ax.set_xlabel("z / m")
ax.set_ylabel("mole fraction / —")
ax.legend()
```

![PBR original vs modified XCO and XCH4](../assets/getting_started/quickstart/pbr_compare_XCH4_XCO.png){ width="60%" }

Activity changes as expected from the TDRC: less CH$_4$ forms and more CO remains.

## Conclusion

In this quickstart you learned how to:

- use a **driver** as the Python wrapper around a DETCHEM binary
- load a packaged **SurfaceMechanism** (and its attached **SpeciesDatabase**)
- run simulations with `.run()` and check `result.success`
- access and plot structured outputs (e.g. via `pandas`)
- investigate kinetic behavior along a reactor with helpers such as `equil()` and thermodynamic DRC
- edit a mechanism (formation enthalpy) and restore reverse kinetics with SurfaceMechanism helpers, then compare activity

## Next steps

- [Batch guide](../guides/batch.md) — more Batch outputs and workflows
- [PBR guide](../guides/pbr.md) — packed-bed API overview
- [SurfaceMechanism](../basics/surface_mechanism.md) — inspect reactions, edit thermo, restore reverse kinetics
- [Running Simulations](../basics/running_simulations.md) — `.run()`, results, caching, cleanup
