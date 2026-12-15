from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

```python
import detchem

mechanism = detchem.Mechanism(
    thermdata=thermdata_file_conent,
    mechanism=mechanism_file_content,
)

surface_model = detchem.SurfaceModel(
    solver={},
    Fcatgeo = {},
    washcoat = {}
)

channel = detchem.Channel(
    zmax = 1.0,
    rmax = 0.1,
    ngrid = 15,
    inlet={
        'T0': 300.0,
        'u0': 1.0,
        'p':1e5,
        'molefracs': {"O2": 0.21, "N2": 0.79},
    },
    solver={}, # optional
    T_profile={}, # optional
    surface_model=surface_model,
    gas_chemistry=False,
    surface_chemistry=True,
)

result = channel.run(
    timeout = 60, # optional
    persist = True, # optional, default = False will create the simulation dir in tmp
)

print(result.output.outg)

import pandas as pd
df_outg = pd.DataFrame(result.output.outg)
df_outg.plt(x="z", y=['XH2', 'XN2'])

import numpy as np
channel.light_off(parameters={"T": np.linspace(273.15, 673.15, 50)})

```
or directly from a .inp file
```python
import detchem

channel = detchem.Channel(dir="../path/to/your/input_dir")
```

```python
import detchem

channel1 = detchem.Channel()
channel2 = detchem.Channel()
channel3 = detchem.Channel()

detchem.run_multiple(
    [
        channel1,
        channel2,
        channel3,
    ],
    max_cores = 4, # optional
)
```

# Possible APIs for detchem codes
## Mechanism
```python
from detchem import SpeciesDatabase, SurfaceMechanism

spec_db = SpeciesDatabase(surface_site='Pd(s)', thermdata=thermdata_file_content)
spec_db.add_moldata(moldata_file_content)

mech = SurfaceMechanism(spec_db, surface_site_density=2.09e-9, mech_string, allow_thermodynamic_inconsistencies=True)
```
```python
from detchem import SurfaceMechanism

mech = SurfaceMechanism(
    surface_site = 'Pd(s)',
    thermdata = thermdata,
    mechanism_file_content = mech_file,
    moldata = moldata # optional
)
```
## Initialize channel
```python
import detchem

# Simple setup from existing simulation folder
# No additional documentation needed
channel = detchem.Channel(
    "../path/to/dir"
)

# Clear seperation of Channel.inp parameters and Mechanism stuff
# Additional documentation about parameters needed
channel = detchem.Channel(
        parameters={
            "inlet": {"T": 373.15}
        },
        surface={
            'surface1': SurfaceMechanism(),
            'surface2': [SurfaceMechanism(), SurfaceMechanism()] # Should I even care about multiple mech files
        },
        gasphase=GasPhaseMechanism() # For now only one gas_phase mechanism
)

# Nice autocomplete for parameters, but no seperation between channel.inp and other files.
# Also not so easy to reuse parameter, if unfamiliar with **kwargs parameter spreading.
channel = detchem.Channel(
    zmax = 1.0,
    rmax = 0.1,
    ngrid = 15,
    inlet={
        'T0': 300.0,
        'u0': 1.0,
        'p':1e5,
        'molefracs': {"O2": 0.21, "N2": 0.79},
    },
    solver={}, # optional
    T_profile={}, # optional
    surface_model=surface_model,
    gas_chemistry=False,
    surface_chemistry=True,
)
```
## Run simulations and use results
### Single Simulation 
```python
# run single simulation
result = channel.run(
    timeout = 60, # optional
    persist = True, # optional, default = False will create the simulation dir in tmp
    dir=f'.simulations/{timestamp}' # optional, default is a tmp dir with uuid
)

# unpack results
if not result.success:
    raise ValueError("Sim not succesfull")

# Output is only loaded on access
# The below print statement executes a csv_parser on outg001.plt
print(result.output.outg) 

# Every output is DataFrame compatible
import pandas as pd
df_outg = pd.DataFrame(result.output.outg)

# Result is also available on channel with additional analysis
print(channel.result.output.outg)
channel.reaction_path_diagram()

    
    
```

### Multiple Simulations
```python
import detchem

channel1 = detchem.Channel()
channel2 = detchem.Channel()
channel3 = detchem.Channel()


# How to handle order.
# 1. Do I want access to the simulations as they finish, similar to a .futures API, 
#    or is it enough to get access to the results, when every single one is finished.
# 2. Is the order enough to make the connection between channel instance and the corresponding result?
#    I can access the results from the channel1.result anyway. Should channel instances get a name?
results = detchem.run_multiple(
    [
        channel1,
        channel2,
        channel3,
    ],
    max_cores = 4, # optional
)


channel1.results.output.outg
```

## Misc
### Light-off
```python
import numpy as np
# 
u0 = 2.266659e+00 # m/s
T0 = 6.261845e+02 # K
T = np.linspace(273.15, 673.15, 50)
u =  u0 * T / T0

# Input should mirror Channel constructor
# 1. String paths to parameter
channel.light_off(parameters={"inlet.T": T, "inlet.u": u})

# 2. Big parameters dict, that gets deep merged
channel.light_off(parameters={
    "inlet": {
        "T": T,
        "u": u,
    }
})

# 3. Explicit arguments for each parameter
channel.light_off(
    inlet={
        'T0': 300.0,
        'u0': 1.0,
    }
)


channel.parameters.modify(
    "inlet.T0", 300.0
)
```

### Reaction-Path diagram
```python
channel.reaction_path_diagram(element='N')
```
### Sensitivity
```python
channel.sensitivity(type='kinetic'|'thermodynamic'|'epsilon')
```
### Equil
```python
channel.equil(n=100)
```