# Running Simulations

## `.run()`

All detchem drivers expose a `.run()` method that executes the simulation:

```python
channel = Channel(...)

result = channel.run() # pbr.run(), equil.run(), ...

# Same object is also stored on the driver
channel.result
```

`.run()` returns a `SimulationResult` once the simulation finishes. The same object is available as `driver.result`.

### Simulation results

`SimulationResult` fields:

- `success`: whether the simulation ran successfully
- `status`: a `SimulationStatus` value (`SUCCESS`, `TIMEOUT`, `DRIVER_ERROR`, `CRASH`, …)
- `directory`: working directory used for the run. The generated simulation input and output files can be found here.
- `logs`: access to the console outputs via `logs.stdout` and `logs.stderr`. Check these if the simulation failed to find out what happened.
- `error_message`: optional text on simulation failure
- `output`: actual simulation results, that are specific to each driver

Check `result.success` before reading `result.output`. Accessing `.output` on a failed run raises `RuntimeError`.

All outputs are pandas-friendly:

```python
import pandas as pd

if result.success:
    df = pd.DataFrame(result.output.outflux)  # Channel example
```

Driver-specific output properties are documented in the corresponding [driver guides](../guides/channel.md),
or use your IDE’s autocomplete (e.g. Ctrl+Space) on `result.output` to see which outputs are available for that driver.

### Run arguments

```python
result = driver.run(
    timeout=60,  # default: None (no timeout)
    license_key=None,  # default: None
    simulation_dir="./simulations",  # default: None → OS temp dir
    ignore_cache=False,  # default: False
    hide_logs=False,  # default: False
)
```

| Argument | Meaning |
| --- | --- |
| `timeout` | Subprocess timeout in seconds. Simulations will be terminated after `timeout` seconds. |
| `license_key` | If set, confirms the license with the binary (`--confirm-agreement -k`) before the run. |
| `simulation_dir` | By default, simulations run in the OS temporary directory. If set, the working directory becomes `{simulation_dir}/{content_hash}` so inputs and outputs are kept on disk. |
| `ignore_cache` | If `False` reuse the cached result. Set `True` to force a clean re-run. |
| `hide_logs` | Suppress cache-hit messaging (and progress prints when used with `run_multiple`). |

## `run_multiple()`

To execute multiple simulations in parallel:

```python
from detchem.utils import run_multiple

results = run_multiple(
    [driver1, driver2, driver3],  # list of DetchemDriver instances
    max_cores=2,  # default: os.cpu_count()
    # Same keyword arguments as driver.run(...), applied to every simulation
    run_driver_args={"ignore_cache": True, "timeout": 60},
)

# Results preserve input order; each driver also gets `.result` updated
driver1.result
results[0]
```

`run_multiple` uses a process pool. `max_cores` defaults to `os.cpu_count()`.

`run_driver_args` is an optional dict of the same keyword arguments accepted by `.run()` (`timeout`, `license_key`, `simulation_dir`, `ignore_cache`, `hide_logs`). Those options are forwarded unchanged to every driver’s `.run(**run_driver_args)`. Progress is printed unless `hide_logs=True` is included in `run_driver_args`.

## Write mechanisms and simulation input files for external usage

py-detchem can export the same files the DETCHEM binaries consume.

### Chemistry writers

```python
mech_text = mech.write_mechanism_legacy()  # legacy Chemkin-style (fixed-column) format
# mech.write_mechanism_new()  # free-form <REACTION>/<STICK> text
thermdata = spec_db.write_thermdata()
moldata = spec_db.write_moldata()
```

### Mechanism format on the driver

Pass `mech_format` when constructing a driver (default `"freeform"`):

- `"freeform"` — inlines reactions under `<MECHANISM>` / `<SURFACE>` in `mechanism.inp` (no `*_mech` sidecars)
- `"legacy"` — writes sidecar `*_mech` files and references them from `mechanism.inp` via `file=`

```python
driver = Surfprobe(
    parameters=...,
    surface=mech,
    species_database=spec_db,
    mech_format="legacy",  # opt into classic sidecar files
)
```

The same setting is used for `render_input_files()`, hashing, and `.run()`.

### Full driver input set

Iterate `render_input_files()` to get `(filename, content)` pairs (application `.inp`, `species.inp`, `thermdata`, mechanism files, `mechanism.inp`, `moldata`, depending on the driver):

```python
import os

out_dir = "detchem_inputs"
os.makedirs(out_dir, exist_ok=True)
for name, content in driver.render_input_files():
    with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
        f.write(content)
```

### Persist a full run tree

Pass `simulation_dir` so inputs and outputs remain under a hash-named subdirectory:

```python
driver.run(simulation_dir="./simulations", ignore_cache=True)
# files land in ./simulations/<sha256>/
```
