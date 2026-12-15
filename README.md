
# What is py-detchem?
`py-detchem` is a python package for running and analyzing DETCHEM™ simulations and mechanisms.

[//]: # (under the hood detchem simulations are run)

The DETCHEM software suite consists of codes for different reactors, such as DETCHEM$^{\text{PBR}}$. Each software suite has its equivalent `py-detchem` class 
which is used to quickly run simulations and analyze the results, without having to manually manage input files or parse output files. 
Most classes also have additional functionalities, such as degree-of-rate (DRC) and reaction-path-analysis functions.

Because most DETCHEM simulations use reaction mechanism consisting of kinetic and thermodynamic parameters,
the `SpeciesDatabase` and `SurfaceMechanism` instances allow for quick modification and analysis of mechanisms specifically.

Full user documentation: https://jakob-jaegerfeld.github.io/py-detchem/

[//]: # (Fortran -> Input and output files. Mention rendering of input files and  parsing of output files)

# Installation
```shell
pip install "git+https://github.com/jakob-jaegerfeld/py-detchem.git"
```

DETCHEM binaries are **not** shipped with this package. Obtain them separately, then link them with the CLI (required before running simulations):

```shell
py-detchem init /path/to/detchem/binaries
```


# Usage
## Simple Example
Load mechanism
```python
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

# Instantiate the species database by loading the thermdata file
spec_db = SpeciesDatabase(
    surface_site="Ru(s)",
    thermdata_content=open("thermdata.dat").read(),
)

# Access species and their values
spec_db.get_species("H(s)").get_hf()

# Instantiate the mechanism by loading the mechanism file 
mech = SurfaceMechanism(
    species_database=spec_db,
    surface_site_density=1.660e-9, # mol/cm²
    mechanism_file_content=open("mechanism.txt").read(),
)

# Check for thermodynamic consistency
mech.is_mechanism_thermodynamically_consistent() # True or False
```
Packaged surface mechanisms
```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

SurfaceMechanism.list() # packaged mechanisms
mech = SurfaceMechanism.load("CO_Methanation_over_Ni")

spec_db = mech.species_database # SpeciesDatabase built from packaged thermdata/moldata
```

Run and plot
```python
from detchem.equil import Equil
import pandas as pd

# Instantiate the equil driver
equil = Equil(
    parameters={
        "species":["H2", "O2", "H2O"],
        "const":["T", "p"],
        "T":300.0,# K
        "p":1e5, # Pa
        "molefracs": {"H2": 0.5, "O2": 0.5, "H2O": 0.0},
    },
    species_database=spec_db,
    surface={"Ru":mech}
)

# Run the simulation
result = equil.run()

if result.success:
    # Results are automatically parsed. 
    # Press ctr+space to see which outputs are available
    result.output.equil # numpy array
    
    # All `py-detchem` results pd.Dataframe compatible
    df = pd.DataFrame(result.output.equil)
    
    # Easy plotting
    df.plot()
```


## SpeciesDatabase and Mechanism classes
- [SpeciesDatabase](src/detchem/SpeciesDatabase/SpeciesDatabase.py)
- [SurfaceMechanism](src/detchem/Kinetics/SurfaceMechanism.py)

## Available drivers
- [Batch](src/detchem/drivers/Batch)
- [Channel](#channel)
- [Equil](#equil)
- [Pbr](#pbr)
- [Surfprobe](#surfprobe)

## Utils
- [Energy Diagrams](src/detchem/utils/EnergyDiagram.py)

# Development
1. Create and activate a virtualenv:
```shell
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

2. Install in editable mode with developer dependencies (pytest, jupyter, docs):
```shell
pip install -e ".[dev,docs]"
```

3. Run tests:
```shell
pytest
```

# Docs
User documentation (Zensical / Material-compatible) lives under `docs/user/`. Build and serve locally:
```
pip install -e ".[docs]"
zensical serve
```

For both developer and docs extras: `pip install -e ".[dev,docs]"`.

# TODO
- Add more drivers: CSTR
- Gas phase mechanisms
- Load simulation parameters from `.inp` files directly, or even complete folders
- render cantera mechanism
- add `.equil()` function to batch driver
- need a way to watch partial results, when simulation fails
- API Reference: separate Public API (imports / symbols) from callable functions on instances so instance methods can be documented in detail

# Possible Todos
- Flux-based mechanism reduction
- Mechanism diff
- GUI
- Add Basin-Hopping Algorithm
- Raw execution (without parsing) from code and from cli (basically a path-to-binaries helper)
- Implement `__str__` functions on the different drivers, driver results, reaction entries and species database entries
- Make Detchem-Adjust part of the package