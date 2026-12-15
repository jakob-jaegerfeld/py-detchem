# Surface models and washcoat

Manual §3.8 (and washcoat theory §2.3). Place **`<SURFACE-MODEL>`** after **`<MECHANISM>`** and before the application block (`<CHANNEL>`, `<BATCH>`, …). Required for simulations with surface species in current DETCHEM versions.

Including a washcoat definition (e.g. `{include washcoat.inp}`) **activates the detailed washcoat model** when a diffusion tag is present inside `<SURFACE-MODEL>`. Channel simulations still require **`washcoat`** under `<SECTION>` to use washcoat physics in the reactor—see [channel INPUT](../channel/INPUT.md).

## Minimal example

```text
<SURFACE-MODEL>
<CHEMSURF>
time=1.
analytical=no
</CHEMSURF>
Fcatgeo=1.
</SURFACE-MODEL>
```

## Top-level options

| member / tag | purpose |
| --- | --- |
| `<CHEMSURF>` | Steady-state surface coverage integration (see below) |
| `Fcatgeo` | Catalytic / geometric area ratio (default 1) |
| `<Fcatgeo>` | Per-surface-type ratios (`Pt 0.75`, `Rh 0.25`, …) |
| `Ageo` | Geometric area [m²] (with `<active_moles>`) |
| `<active_moles>` | Convert active moles + Γ to Fcat/geo |
| `Eff_Model` / `<EFF_MODEL>` | Effectiveness-factor species (with diffusion tag present) |
| `<MOLECULAR_DIFF>`, `<KNUDSEN_DIFF>`, `<MIXED_DIFF>`, `<RANDOM_PORE>` | Detailed washcoat diffusion (pick one) |
| `<OUTS>` | Modified species list for OUTS output |

Section-level **`Fcatgeo`** (channel) **multiplies** `<SURFACE-MODEL>` values.

## `<CHEMSURF>`

Integrates surface coverages toward steady state for given gas-phase state.

| key | default | notes |
| --- | --- | --- |
| `time` | 1 s | Integration time; shorten only for transient surface effects |
| `hini` | 1e-8 s | Initial step |
| `rTol` | 1e-4 | Relative tolerance |
| `aTol` | 1e-20 | Absolute tolerance |
| `maxIter` | unlimited | |
| `analytical` | no | yes = analytical Jacobian |
| `write file` | no | `chemsurf.plt` on first call (ignored with detailed washcoat) |

## Fcat/geo

Reaction rates are per **ideal flat** catalytic area. **`Fcatgeo`** scales to real washcoat/roughness. Define globally, per surface type via `<Fcatgeo>`, or via `<active_moles>` + `Ageo` and site density from `<SPECIES>`. With **UDF** global mechanisms, often set **`Fcatgeo=1`** and embed area in the rate, or include the catalyst surface species on `<UDF-Reaction>` so scaling applies.

## Washcoat diffusion models

One of `<MOLECULAR_DIFF>`, `<KNUDSEN_DIFF>`, `<MIXED_DIFF>`, `<RANDOM_PORE>` inside `<SURFACE-MODEL>` enables the **detailed** reaction–diffusion model (expensive). Put definitions in e.g. `washcoat.inp` and toggle `{include washcoat.inp}`.

Common structure:

```text
<MIXED_DIFF>
<ZONE>
thickness=1.d-4
ngrid=10
aspect=1
</ZONE>
porosity=0.5
tau=3
diameter=1.d-6
<SOLVER>
time=10
hini=1.d-4
particle_shape=sphere
</SOLVER>
</MIXED_DIFF>
```

### `<ZONE>`

| key | meaning |
| --- | --- |
| `ngrid` | Grid points |
| `aspect` | Adjacent cell size ratio (default 1) |
| `thickness` | Washcoat thickness [m] |

Multiple `<ZONE>` blocks possible; **`zone2:`** starts a second layer with new porosity/diameter/`relative_load` (catalyst loading ratio between layers; `relative_load=0` for inactive layer). Cannot assign different **`Fcatgeo`** per layer (same coating composition).

### `<MACRO>` / `<MICRO>`

Required for **`<RANDOM_PORE>`** (macro/micro porosity and pore diameters). Other models set porosity and diameter once without these tags.

### `<SOLVER>` (washcoat)

| key | default | notes |
| --- | --- | --- |
| `time` | 1 s | |
| `hini` | 1e-8 | |
| `rTol` / `aTol` | 1e-4 / 1e-20 | |
| `maxiter` | no limit | |
| `particle_shape` | slab | `sphere`, `cylinder`, `slab`, `sphereT`, `slabT` |
| `pelletRadius` | from thickness | For partial pellet coatings |
| `surf units mol m3 sec` | n | y ⇒ rates already mol/m³/s (γ = Fcatgeo); needed for PBR/PFR consistency |
| `gamma const` | auto | User γ override |

Spherical/cylindrical γ formulas tie to **`FCatGeo`**, thickness, and optional pellet radius (manual §2.3.2).

## Effectiveness factor model

Faster alternative: keep `<MIXED_DIFF>` (or similar) geometry **`porosity`**, **`tau`**, **`diameter`**, **`thickness`**, but use dummy **`ngrid`** / short **`time`** and set:

```text
EFF_MODEL = CO
```

or `<EFF_MODEL>` with several species (most limiting Thiele modulus wins). Optional **`threshold`** minimum mole fraction for the calculation. All surface rates multiply by one **η**. Output columns **`eff factor`** and **`eff index`** identify η and limiting species index.

Detailed vs effectiveness: detailed solves profiles; effectiveness applies a single η from one representative consuming species.

## Activation pattern (channel)

1. Define washcoat under `<SURFACE-MODEL>` (include or inline).
2. Enable in reactor: `<SECTION> … washcoat …`.

Without step 2, included washcoat data alone does not turn on channel washcoat coupling.
