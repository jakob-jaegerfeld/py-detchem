# DETCHEMCHANNEL example

```text
{include species.inp}
{include mech.inp}
<SURFACE-MODEL>
<CHEMSURF>
hini=1.d-10
time=1.d0
</CHEMSURF>
<Fcatgeo>
Pt 1
</Fcatgeo>
{include washcoat.inp}
</SURFACE-MODEL>
<CHANNEL Version=2.0>
<BASICS>
title="EXAMPLE DETCHEM V2.0"
ngrid=15
zmax=0.1
rmax=0.001
</BASICS>
<SECTION>
gaschem=y
<WALL>
surfchem=y
mechanism="Pt"
</WALL>
</SECTION>
<SOLVER>
hini=1.d-10
hmax=0.01
</SOLVER>
<OUTPUT>
outg=y
outs=y
summary=y
file=1
copy=y
monitor=1
</OUTPUT>
<INLET>
T0=300
u0=0.1
p=1.00e5
<MOLEFRAC>
NO2 0.1
N2 *
</MOLEFRAC>
</INLET>
<TPROFILE>
<DISCRETE>
0.000 1123
</DISCRETE>
</TPROFILE>
</CHANNEL>
```

Running this case with the current binary may also produce **`rates.txt`** (undocumented; see [OUTPUT.md](./OUTPUT.md#undocumented-binary-output)).
