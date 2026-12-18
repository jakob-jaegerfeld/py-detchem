# DETCHEMSURFPROBE input (`surfprobe.inp`)

Shared species, mechanism, surface models: [_shared/README.md](../_shared/README.md).

The input file begins with species and mechanism definitions (inline or `{include …}`). The run directory must also contain `thermdata` and `moldata`. Alternatively, a pre-processed `detchem.inp` may be included. An optional `<SURFACE-MODEL>` block may appear before `<SURFPROBE>` (see [_shared/surface-models.md](../_shared/surface-models.md)).

Primary key spellings below prefer **examples**; unit-bearing forms such as `T/K` and `p/Pa` appear in the corpus.

## `<SURFACE-MODEL>` (optional preamble)

Typical corpus content: `<CHEMSURF>` and `Fcatgeo`. The same washcoat diffusion models as other DETCHEM applications may appear inside `<SURFACE-MODEL>` (one of `<MOLECULAR_DIFF>`, `<KNUDSEN_DIFF>`, `<MIXED_DIFF>`, `<RANDOM_PORE>`, plus optional `Eff_Model` / `<EFF_MODEL>`). Full washcoat field lists live in [_shared/surface-models.md](../_shared/surface-models.md). The current Surfprobe example does **not** exercise washcoat tags; they remain valid input.

### `<CHEMSURF>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `time` | float | no | `1` | — | s |
| `analytical` | bool | no | no | — | — |
| `write_file` | bool | no | no | `write file` | — |
| `hini` | float | no | `1e-8` | — | s |
| `rTol` | float | no | `1e-4` | `rtol` | — |
| `aTol` | float | no | `1e-20` | `atol` | — |

`write_file=yes` may produce `chemsurf.plt` on the first CHEMSURF call (see [OUTPUT.md](./OUTPUT.md)).

### Top-level SURFACE-MODEL members

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `Fcatgeo` | float | no | `1` | `Fcat/geo` | — |

### Washcoat diffusion (optional)

Pick **one** diffusion tag when enabling the detailed washcoat model: `<MIXED_DIFF>`, `<RANDOM_PORE>`, `<MOLECULAR_DIFF>`, or `<KNUDSEN_DIFF>`. Common nested keys (`<ZONE>`, porosity/`tau`/`diameter`, `<SOLVER>`, and for random-pore `<MACRO>` / `<MICRO>`) match the shared surface-models notes. Pair with `eff_model` / `<EFF_MODEL>` species when using effectiveness factors.

## `<SURFPROBE>`

Ambient conditions and gas-phase composition for a constant-state surface coverage integration.

### Scalar members

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| `T` | float | — | — | `temperature`, `T/K` | K |
| `p` | float | — | — | `pressure`, `p/Pa` | Pa |

The corpus writes unit-bearing members `T/K` and `p/Pa`. Manual forms `T=` / `temperature=` and `p=` / `pressure=` are equivalent aliases.

### `<GASPHASE>`

Holds either `<MOLEFRAC>` or `<MASSFRAC>` (not both). One species may use `*` instead of a numeric value to balance the composition to unity (manual; not used in the current corpus case).

#### `<MOLEFRAC>` / `<MASSFRAC>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| *(line)* species name | string | yes | — | — | — |
| *(line)* fraction | float or `*` | yes | — | — | — |

### `<SURFACE>` (optional)

Optional surface block. Initial coverages are specified under nested `<INITIAL>`. When omitted, DETCHEM uses the initial coverages from the species definition. Documented in the manual; **not** present in `examples/surfprobe/NO-O2-sg/`.

#### `<INITIAL>`

| key | type | required | default | aliases | unit |
| --- | --- | --- | --- | --- | --- |
| *(line)* species name | string | yes | — | — | — |
| *(line)* coverage | float or `*` | yes | — | — | — |

One species may use `*` instead of a numeric value to balance coverages to unity.
