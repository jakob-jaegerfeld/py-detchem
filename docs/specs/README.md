# DETCHEM input specs (py-detchem)

Structured notes from the DETCHEM user manual for parsers and run setup. Not a substitute for the full PDF.

## Shared (all applications)

Start here: [_shared/README.md](./_shared/README.md)

| | |
| --- | --- |
| [Conventions](./_shared/conventions.md) | Cross-app habits and file layout |
| [Preprocessor & units](./_shared/input-preprocessor.md) | `{include}`, `{define}`, `[units]` |
| [thermdata / moldata](./_shared/data-files.md) | Auxiliary databases |
| [Species & mechanism](./_shared/species-and-mechanism.md) | `<SPECIES>`, `<MECHANISM>`, classic `.mech` files |
| [Surface models](./_shared/surface-models.md) | `<SURFACE-MODEL>`, washcoat |
| [Fundamentals](./_shared/fundamentals.md) | Ch. 2 concepts (physics) |

Raw extracts: [_raw/](./_raw/) (`general-input.txt`, per-app `.txt`).

## Applications in this repo

| App | Input | Output | Example | Schema |
| --- | --- | --- | --- | --- |
| Equil | [equil/INPUT.md](./equil/INPUT.md) | [equil/OUTPUT.md](./equil/OUTPUT.md) | [equil/EXAMPLE.md](./equil/EXAMPLE.md) | [SCHEMA.yaml](./equil/SCHEMA.yaml) |
| Batch | [batch/INPUT.md](./batch/INPUT.md) | [batch/OUTPUT.md](./batch/OUTPUT.md) | [batch/EXAMPLE.md](./batch/EXAMPLE.md) | [SCHEMA.yaml](./batch/SCHEMA.yaml) |
| Channel | [channel/INPUT.md](./channel/INPUT.md) | [channel/OUTPUT.md](./channel/OUTPUT.md) | [channel/EXAMPLE.md](./channel/EXAMPLE.md) | [SCHEMA.yaml](./channel/SCHEMA.yaml) |
| CSTR | [cstr/INPUT.md](./cstr/INPUT.md) | [cstr/OUTPUT.md](./cstr/OUTPUT.md) | [cstr/EXAMPLE.md](./cstr/EXAMPLE.md) | [SCHEMA.yaml](./cstr/SCHEMA.yaml) |
| PBR | [pbr/INPUT.md](./pbr/INPUT.md) | [pbr/OUTPUT.md](./pbr/OUTPUT.md) | [pbr/EXAMPLE.md](./pbr/EXAMPLE.md) | [SCHEMA.yaml](./pbr/SCHEMA.yaml) |
| Surfprobe | [surfprobe/INPUT.md](./surfprobe/INPUT.md) | [surfprobe/OUTPUT.md](./surfprobe/OUTPUT.md) | [surfprobe/EXAMPLE.md](./surfprobe/EXAMPLE.md) | [SCHEMA.yaml](./surfprobe/SCHEMA.yaml) |

### SCHEMA.yaml conventions

Shared across application schemas:

- Bool defaults are YAML `true` / `false` (DETCHEM `y`/`n` is a render concern).
- Primary keys prefer example/underscore spellings; spaced manual forms are `aliases`.
- Every input key/block has `coverage: both | manual_only | example_only`.
- `output.files` use `name` + `pattern` (+ `example` when known); `enabled_by` is a member name, `always`, or `null`.
