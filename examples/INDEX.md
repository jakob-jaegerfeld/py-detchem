# Example index

Tag/key inventory from application `.inp` files. Use this before generating `docs/specs/<binary>/SCHEMA.yaml`.

---

## Channel (`channel.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `channel/A-B-generic/` | Minimal surface-only; inline chem | SURFACE-MODEL (CHEMSURF, Fcatgeo), CHANNEL, BASICS, SECTION (gaschem=n, WALL surfchem=y), SOLVER, OUTPUT (outg/outs/outflux/summary/molefrac), INLET MOLEFRAC, TPROFILE DISCRETE | `outg001.plt`, `outs001.plt`, `outflux001.plt`, `output.txt` |
| `channel/NO-O2-g/` | Gas chemistry only | `{include}`, CHANNEL, BASICS, SECTION (gaschem=y, surfchem=n), SOLVER, OUTPUT (outs=n, copy=y), INLET MASSFRAC, TPROFILE DISCRETE | `outg001.plt`, `channel001.inp`, `output.txt` |
| `channel/NO-O2-sg/` | Surface + gas + washcoat | SURFACE-MODEL (CHEMSURF, Fcatgeo, MIXED_DIFF+ZONE/SOLVER, eff_model), SECTION mechanism="Pt", OUTPUT outflux+molefrac+copy, MASSFRAC | `outg001.plt`, `outs001.plt`, `outflux001.plt`, `channel001.inp` |
| `channel/NO-O2-sg-planar/` | Planar annular, 3 sections, INWALL | BASICS planar/rmin/rmax + units, multi SECTION+to, WALL + INWALL (boundary/surfchem), MASSFRAC with units | `outg001.plt`, `outs001.plt`, `outflux001.plt` |
| `channel/NO-O2-2sections/` | 2 sections, wall Fcatgeo | multi SECTION+to, WALL Fcatgeo × SURFACE-MODEL Fcatgeo, mechanism="Pt", MASSFRAC, copy | `outg001.plt`, `outs001.plt`, `channel001.inp` |

**Coverage gaps (add later if needed):** LINEAR/ISOTHERM TPROFILE, TOLERANCE, random_pore, Sherwood, paraviewOut, adiabatic wall, bulk solver species.

---

## Equil (`equil.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `equil/manual_example/` | Manual single-T + condensed C | SPECIES, CONDENSED, T=, `const p T`, MOLEFRAC `*`, atol/rtol/Ttol | `equil.plt`, `equil2.plt` |
| `equil/manual_example/T_range_generated/` | T sweep variant | SPECIES, CONDENSED, `<T> from…to…step…`, `const p T`, MOLEFRAC, tolerances | `equil.plt`, `equil_plt.csv` |
| `equil/methane/` | T range + unit-bearing p | CONDENSED dens `[g/cm3]`, `p=…[hPa]`, `<T>` with `[degC]`/`[K]`, `const p T` | `equil.plt`, `output.txt` |
| `equil/water/` | Fixed-V liquid water | CONDENSED H2O(L), `p`/`V` units, `<T>` range, **`const V T`** | `equil.plt`, `output.txt` |

**Coverage gaps:** MASSFRAC inlet (if supported), other constraint combos beyond `const p T` / `const V T`, cases without CONDENSED.

---

## Batch (`batch.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `batch/manual_example_pT/` | Fixed V; P+T profiles | solver_id, V/m3, A/m2, time, h/hmax/rtol/atol, MOLEFRAC, **P_PROFILE**, **T_PROFILE**, OUTPUT (mole/concentration/mole_fraction/mass_fraction/fileNr/dt_out/monitor) | `batch_{n,c,x,y}_001.plt` |
| `batch/manual_example_V/` | V profile + const T (DAESOL) | solver_id=1, p/Pa, **V_PROFILE**, **CONST_QUANTITY** (T, const_quantity=Q, surf_thermdata), OUTPUT suite | `batch_{n,c,x,y}_001.plt`, `DAESOL.ERG` |
| `batch/manual_example_VT/` | V+T profiles | p/Pa, V_PROFILE + T_PROFILE, solver_id=0, OUTPUT suite | `batch_{n,c,x,y}_001.plt` |
| `batch/NO-O2/` | Compact NO2 case + includes | `{include}`, MOLEFRAC `*`, short T_PROFILE + V_PROFILE, OUTPUT mass_fraction=n; commented SENSITIVITY | `batch_{n,c,x}_001.plt`, `output.txt` |

**Coverage gaps:** active `<SENSITIVITY>`, H const_quantity, cases without profiles, mass-only output combos.

---

## PBR (`pbr.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `pbr/CPOX/` | Rh CPOX; surface-only; isothermal | `{include}`, SURFACE-MODEL (CHEMSURF, Fcatgeo), PBR GEOMETRY/SECTION/WALL, INITIAL **MOLEFRAC**, PROCESS isothermal=y, SOLVER+IPos, OUTPUT coverages | `PBR-{molefracs,massfracs,coverages}00001.plt`, `output.txt` |
| `pbr/CPOX-mechID/` | 2 sections; **mechID** + **Fcat/geo** | SURFACE-MODEL (rtol/atol), multi SECTION, WALL radial/Biot/Nusselt methods, INITIAL **MASSFRAC**, PROCESS isothermal=n | `PBR-{molefracs,massfracs}00001.plt`, `output.txt` |
| `pbr/DRM/` | Ni DRM + UDF surface rxn | SURFACE-MODEL Fcatgeo, SECTION+a/v, WALL cal methods, MASSFRAC, non-isothermal | `PBR-{molefracs,massfracs}00001.plt`, `output.txt` |
| `pbr/NO-O2-sg/` | Gas+surface NO2; axial T | SURFACE-MODEL, SECTION gas+surf, PROCESS isothermal=y + **axial_T_profile**, **`<T-PROFILE>`**, OUTPUT mole only | `PBR-molefracs00001.plt`, `output.txt` |
| `pbr/pbr-vbf-chen-gasphase-impurities/` | Chen methanol; gas UDF; pseudo-homogeneous | No SURFACE-MODEL, cylindrical particles, gas_chem=y, **pseudo_homogeneous=y**, **write_transfer_coeff=y**, MASSFRAC | `PBR-{molefracs,massfracs}00001.plt`, `output.txt` |
| `pbr/pbr-vbf-chen-surface-impurities/` | Chen; surface UDF; continuity + U | SURFACE-MODEL, surf_chem=y, **overall_heat_trans_coeff**, **continuity_eq=y**, MASSFRAC | `PBR-{molefracs,massfracs}00001.plt`, `output.txt` |

**Coverage gaps (add later if needed):** adiabatic=y, mass_transfer, T_solid_balance, shell_side_energy_equation/COOLANT, REACTION-FLOW, CUSTOM, washcoat MIXED_DIFF/CONST_DIFF, non-cylindrical reactors, `pbr_transient`.

---

## CSTR (`cstr.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `cstr/manual_example/` | Manual NO₂/N₂ CSTR (adiabatic) | `{include}`, SURFACE-MODEL CHEMSURF, INITIAL/INLET MOLEFRAC `*`, Vflux, p/Pa, volume, surface, isothermal=n, fileNr, dt_out, ini_surf | *(input-only synthetic; no `.plt` yet)* |

**Coverage gaps:** CASCADE, UDF volume, MASSFRAC, COVERAGE, TPD `dT/s`/`dT/min`, `thermal_coverage_contribution`, binary run outputs.

---

## Surfprobe (`surfprobe.inp`)

| Path | What it exercises | App tags / keys | Notable outputs |
|------|-------------------|-----------------|-----------------|
| `surfprobe/NO-O2-sg/` | Manual-style NO₂/N₂ Pt surface probe | `{include}`, SURFACE-MODEL (CHEMSURF time/analytical/write_file, Fcatgeo), SURFPROBE T/K + p/Pa, GASPHASE MOLEFRAC | `output.txt`, `chemsurf.plt` |

**Coverage gaps:** MASSFRAC, `*` balance, `<SURFACE>` initial coverages, washcoat SURFACE-MODEL tags.

---

## Summary counts

| Binary | Cases | Ready for SCHEMA.yaml? |
|--------|------:|------------------------|
| Channel | 5 | Yes — good tag diversity |
| Equil | 4 (incl. nested T-range) | Yes |
| Batch | 4 | Yes — constraint modes covered |
| CSTR | 1 | Yes — specs + SCHEMA for manual_example |
| PBR | 6 | Yes — after specs (good chemistry/geometry diversity) |
| Surfprobe | 1 | Yes — specs + SCHEMA for NO-O2-sg |

No folder renames were applied; case names are already descriptive enough for agent work.
