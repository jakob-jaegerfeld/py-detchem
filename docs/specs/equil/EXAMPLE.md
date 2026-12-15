# DETCHEMEQUIL example

Single-temperature, constant pressure and temperature (`const p T`), from manual section 7.2.1.

```text
<EQUIL>
<SPECIES>
H2 O2 OH H2O H O H2O2 CH4 CO2 CO N2
</SPECIES>
<CONDENSED>
C 2260
</CONDENSED>
T=1000
const p T
<MOLEFRAC>
CH4 0.15
O2 0.15
N2 *
</MOLEFRAC>
atol=1.d-20
rtol=1.d-6
Ttol=0.1
</EQUIL>
```

Place matching `thermdata` and `moldata` in the run directory. For a temperature sweep, replace `T=1000` with `<T> from 500 to 1200 step 50 </T>`.
