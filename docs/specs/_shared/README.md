# Shared DETCHEM input documentation

Material that applies across executables (equil, batch, channel, and others). Application-specific blocks live under [equil](../equil/INPUT.md), [batch](../batch/INPUT.md), and [channel](../channel/INPUT.md).

| doc | manual source | contents |
| --- | --- | --- |
| [conventions.md](./conventions.md) | Ch. 3 (cross-cutting) | Run layout, syntax habits, exclusivity, composition |
| [input-preprocessor.md](./input-preprocessor.md) | §3.1 | `{include}`, `{define}`, `{do}`, units in `[…]`, comments |
| [data-files.md](./data-files.md) | §3.2–3.3 | `thermdata`, `moldata` |
| [species-and-mechanism.md](./species-and-mechanism.md) | §3.4–3.7 | `<SPECIES>`, `<MECHANISM>`, classic `.mech` files |
| [surface-models.md](./surface-models.md) | §3.8 | `<SURFACE-MODEL>`, washcoat, CHEMSURF, effectiveness |
| [fundamentals.md](./fundamentals.md) | Ch. 2 | Model concepts (not input syntax) |

Raw extract (for search/agents): [_raw/general-input.txt](../_raw/general-input.txt).

**Typical file order** in batch/channel-style inputs:

1. Preprocessor commands (optional)
2. `{include species.inp}` / `{include mech.inp}` or inline `<SPECIES>` and `<MECHANISM>`
3. `thermdata` and `moldata` in the run directory, or `{thermdata …}` / `{moldata …}` / `{include detchem.inp}`
4. `<SURFACE-MODEL>` (optional; required when surface chemistry or washcoat models apply)
5. Application root block (`<BATCH>`, `<CHANNEL>`, `<EQUIL>`, …)
