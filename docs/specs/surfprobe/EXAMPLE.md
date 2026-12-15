# DETCHEM$^{\text{SURFPROBE}}$ example

Corpus case: [`examples/surfprobe/NO-O2-sg/`](../../../examples/surfprobe/NO-O2-sg/). Matches the manual §6.2 NO₂/N₂ surface probe (Pt surface mechanism `noo2sm`, gas mechanism `noo2m`).

```text
{include species.inp}
{include mech.inp}

<SURFACE-MODEL>
  <CHEMSURF>
    time=100
    analytical=no
    write_file=yes
  </CHEMSURF>
  
  Fcatgeo = 1

</SURFACE-MODEL>

<SURFPROBE>
  T/K    = 1200
  p/Pa    = 1.0d05

  <GASPHASE>
    <MOLEFRAC>
      NO2  0.1
      N2    0.9
    </MOLEFRAC>
  </GASPHASE>

</SURFPROBE>
```

Place matching `thermdata` and `moldata` in the run directory (example ships `thermdata`; mechanism files `noo2m` / `noo2sm` are referenced from `mech.inp`). Screen output for this case is stored as `output.txt`.
