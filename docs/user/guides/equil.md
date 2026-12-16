# Equil guide

!!! example "Jupyter Notebook"
    Download the runnable example for this page: [`equil.ipynb`](../notebooks/equil.ipynb)

Short how-to for running DETCHEM$^{\text{EQUIL}}$ through the Python API.

## Import

```python
from detchem.equil import Equil, EquilParameters
```

## Typical workflow

1. Build a `SpeciesDatabase` (thermodynamic data) covering the species of interest.
2. Fill an `EquilParameters` dict (species list, held properties, composition, optional `T` sweep / condensed phases).
3. Construct `Equil(...)` and call `.run()`.
4. Inspect the returned `EquilResult` (and any written output files).

## Run simulation

Equil needs thermodynamics only (no kinetic mechanism). A packaged surface mechanism is a convenient way to get a ready-made `SpeciesDatabase`:

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.equil import Equil, EquilParameters
import pandas as pd

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database

equil = Equil(
    parameters=EquilParameters(
        species=["H2", "CO", "CO2", "CH4", "H2O", "AR"],
        const=["p", "T"],
        T=673.15,
        p=1e5,
        molefracs={"CO": 0.1, "H2": 0.4, "AR": "*"},
    ),
    species_database=spec_db,
)

result = equil.run()
```

`const` holds exactly two properties from `{p, V, T, S, H}` (examples commonly use `p T` or `V T`). Temperature may be a scalar (single point), a list, or a range dict with `from` / `to` / `step`.

## Outputs

### equil

Parsed `equil.plt`: thermodynamic state plus molar amounts (`n*`) and mole fractions (`X*`).

```python
print(pd.DataFrame(result.output.equil).iloc[0].to_dict())
```

```text title="Output"
{'T0': 673.15, 'p': 100000.0, 'V': 0.0008057919, 'T': 673.15, 'S': 2.738253, 'H': -412.8591, 'G': -2256.114, 'nH2': 0.001989164, 'nCO': 4.514831e-06, 'nCO2': 4.722755e-05, 'nCH4': 0.001734967, 'nH2O': 0.00168774, 'nAR': 0.008933548, 'XH2': 0.1381636, 'XCO': 0.0003135917, 'XCO2': 0.003280338, 'XCH4': 0.1205076, 'XH2O': 0.1172273, 'XAR': 0.6205076}
```

## Temperature range

Pass a `T` range to sweep equilibrium composition versus temperature:

```python
import matplotlib.pyplot as plt
plt.style.use('default')

equil_range = Equil(
    parameters=EquilParameters(
        species=["H2", "CO", "CO2", "CH4", "H2O", "AR"],
        const=["p", "T"],
        T={"from": 500.0, "to": 1000.0, "step": 25.0},
        p=1e5,
        molefracs={"CO": 0.1, "H2": 0.4, "AR": "*"},
    ),
    species_database=spec_db,
)

result_range = equil_range.run()

df = pd.DataFrame(result_range.output.equil)
equil_plot = df.plot(
    x="T",
    y=["XH2", "XCO", "XCO2", "XCH4", "XH2O"],
    xlabel="T / K",
    ylabel="mole fraction / —",
)
```
![Equilibrium mole fractions vs temperature](../assets/guides/equil/equil_molefracs.png){ width="60%" }

## Next

See the [Equil driver reference](../driver/equil.md) for parameters, outputs, and API details.
