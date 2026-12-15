# Surfprobe: NO-O2-sg

Manual-style surface probe for NO₂/N₂ on Pt (`noo2sm` / `noo2m`).

**Exercises:** `{include}`, SURFACE-MODEL (CHEMSURF time/analytical/write_file, Fcatgeo), SURFPROBE (T/K, p/Pa), GASPHASE MOLEFRAC.

**Notable outputs:** `output.txt` (screen; Coverage after / Fluxes), `chemsurf.plt` (from write_file=yes).
