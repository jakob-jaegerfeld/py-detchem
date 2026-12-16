# DETCHEMCSTR example

Manual-style NO₂/N₂ CSTR with surface model, adiabatic enthalpy solve, and fixed volume.

```text
{include species.inp}
{include mech.inp}
<SURFACE-MODEL>
<CHEMSURF>
time=1.
</CHEMSURF>
</SURFACE-MODEL>
<CSTR>
<INITIAL>
T = 1200
<MOLEFRAC>
NO2 0.1
N2 *
</MOLEFRAC>
</INITIAL>
<INLET>
T = 1200
<MOLEFRAC>
NO2 0.1
N2 *
</MOLEFRAC>
Vflux = 0.01
</INLET>
p/Pa= 100000
time=100
volume = 1
surface = 1
isothermal=n
fileNr=1
dt_out=0.05
ini_surf=n
</CSTR>
```
