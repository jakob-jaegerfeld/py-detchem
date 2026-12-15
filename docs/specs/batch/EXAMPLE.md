# DETCHEMBATCH example

Volume and temperature profiles; initial pressure without a pressure profile (reactor type 1).

```text
{include species.inp}
{include mech.inp}
<BATCH>
solver_id = 0
p/Pa = 8000.d0
A/m2 = 1.0
time = 100
h = 1.0e-08
hmax = 1.d0
rtol = 1.0e-02
atol = 1.0e-09
<MOLEFRAC>
C3H6 0.996
CH4 0.003
C3H8 0.001
</MOLEFRAC>
<V_PROFILE>
0.0 1.5
30.0 1.0
70.0 1.5
100.0 1.0
</V_PROFILE>
<T_PROFILE>
0.0 1173
50.0 1273
100.0 1173
</T_PROFILE>
<OUTPUT>
mole = y
concentration = y
mole_fraction = y
mass_fraction = y
fileNr = 1
dt_out = 0.01
monitor = 1
</OUTPUT>
</BATCH>
```
