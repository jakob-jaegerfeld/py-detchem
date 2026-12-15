# API Reference page template

Maintainer checklist for `docs/user/driver/` and `docs/user/api/`.
See `.cursor/rules/api-reference-structure.mdc`.

Copy the skeleton. Delete every optional section you are not filling yet.

~~~markdown
# Name

One-line role.

## Overview

Two to four sentences. Link tutorials to the matching guide.

## Public API

Import from `detchem…`:

| Symbol | Role |
| --- | --- |
| `…` | … |

```python
from detchem… import …
```

## Construction

Constructor / factory dependencies (omit if none).

## Parameters

Short mutual-exclusion / defaults note, then **every leaf parameter**:

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `inlet.u0` | `float \| str` | *(required)* | Inlet velocity. |
| `OUTPUT.mole` | `bool` | `true` (wrapper default) | Write mole amounts. |

- Dotted paths for nesting; `name[]` for list elements.
- Type = value type (`float`, `bool`, …), not TypedDict class names.
- Default: `*(required)*`, `omit → DETCHEM`, or injected `ensure_default_*` value.

## Running

Minimal call pattern (omit if not invokable).

## Results and outputs

Result fields / files (omit if none).

## Related

- [Matching guide](…)
- Examples under `examples/…/` (if any)
~~~
