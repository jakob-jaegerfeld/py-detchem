# py-detchem

**py-detchem** is a Python suite for running and analysing DETCHEM simulations and mechanisms.

Use the Python API to configure reactor drivers, run DETCHEM binaries, and work with structured outputs—without hand-editing input files or parsing output files yourself.

## What it does

- **Drivers** — `Batch`, `Channel`, `Equil`, `PBR`, and `Surfprobe` classes that render inputs, run the simulation, expose parsed results and offer additional functionalities such as degree of rate control or reaction pathway analysis
- **Mechanisms** — `SpeciesDatabase` and `SurfaceMechanism` for loading, editing, and analysing kinetic/thermodynamic data (including number of packaged mechanisms)
- **Analysis** — extras on top of a run where available (for example degree of rate control)

## DETCHEM binaries

DETCHEM binaries are **not** shipped with py-detchem. Obtain them separately by contacting ... and link them as described under [Installation](getting_started/installation.md).

For a detailed description of the reactor models, refer to the DETCHEM manual.

## API sketch

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.surfprobe import Surfprobe, SurfprobeParameters  # or Channel, Equil, …

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
driver = Surfprobe(parameters=SurfprobeParameters(...), surface=mech, …)

result = driver.run()
if result.success:
    print(result.output)  # driver-specific fields
```

## Documentation 
This documentation includes detailed examples of how to use `py-detchem`. All examples use the `CO_Methanation_over_Ni` microkinetic model, that is provided as part of the package (for details see [Packaged mechanisms](utils/packaged_mechanisms.md)).


- **Getting started** — [What is py-detchem?](getting_started/what_is_pydetchem.md), [Installation](getting_started/installation.md), [Quickstart](getting_started/quickstart.md)
- **Basics** — [SpeciesDatabase](basics/species_database.md), [SurfaceMechanism](basics/surface_mechanism.md), [Running Simulations](basics/running_simulations.md)
- **Driver guides** — how-tos for [Batch](guides/batch.md), [Channel](guides/channel.md), [Equil](guides/equil.md), [PBR](guides/pbr.md), [Surfprobe](guides/surfprobe.md)
- **Catalytic experiments** — [Light-off](guides/light_off.md)
- **Utils** — [CLI](utils/cli.md), [Packaged mechanisms](utils/packaged_mechanisms.md), [Energy diagrams](utils/energy_diagram.md)
- **API Reference** — drivers ([Batch](driver/batch.md), [Channel](driver/channel.md), [Equil](driver/equil.md), [PBR](driver/pbr.md), [Surfprobe](driver/surfprobe.md)), [SpeciesDatabase](api/species_database.md), [SurfaceMechanism](api/surface_mechanism.md), and utils ([CLI](api/cli.md), [Packaged mechanisms](api/packaged_mechanisms.md), [Energy diagrams](api/energy_diagram.md))

## Next steps

- [Installation](getting_started/installation.md) — install the package and link binaries
- [Quickstart](getting_started/quickstart.md) — run your first simulation
- [Running Simulations](basics/running_simulations.md) — `.run()`, results, caching, and cleanup
