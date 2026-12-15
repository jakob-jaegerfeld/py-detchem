# DETCHEMSURFPROBE output

DETCHEMSURFPROBE is primarily a **screen-output** tool. There is no Tecplot application profile analogous to Channel/Equil `.plt` files. The py-detchem driver captures the binary stdout as `stdout.log` and exposes steady surface coverages.

## Structured driver result

| field | source | notes |
| --- | --- | --- |
| `coverages` | Screen block starting with `Coverage after … s:` | Species name → coverage fraction after the CHEMSURF integration time |

From the coverage block in `examples/surfprobe/NO-O2-sg/output.txt`:

```text
 Coverage after    100.00000000000000      s:
 PT(s)     :    0.44510821735842770
 O(s)      :    0.55478603279999639
 NO2(s)    :     1.0550724460620868E-004
 NO(s)     :     1.3443609410418216E-007
```

## Screen sections (order)

1. **Banner** — DETCHEM / SURFPROBE version.
2. **Initial Values** — integration time (0), T, p; gas mass/mole fractions and concentrations; **Initial Coverage**.
3. **LIMEX** solver banner.
4. **Coverage after `<time>` s** — steady (or near-steady) coverages.
5. **Fluxes at surface** — molar and mass fluxes per gas species; net surface mass flux.
6. **d(Coverage)/dt after `<time>` s** — residual coverage rates (use to judge steady state).

Fluxes and `d(Coverage)/dt` remain screen-only in the current driver API (not exposed as `SurfprobeOutput` properties).

## Optional file artifacts

| file | enabled by | notes |
| --- | --- | --- |
| `chemsurf.plt` | `write_file=yes` under `<CHEMSURF>` | Present in `examples/surfprobe/NO-O2-sg/`; not part of `SurfprobeOutput`. |
| `stdout.log` / `output.txt` | always (successful capture) | Driver reads `stdout.log`; example corpus stores the same text as `output.txt`. |
