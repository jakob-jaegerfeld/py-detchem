# DETCHEMPBR example

Canonical snippet (aligned with `examples/pbr/NO-O2-sg/` plus coverages from the manual §13.4 example):

```text
{include species.inp}
{include mech.inp}

<SURFACE-MODEL>
  <CHEMSURF>
    hini=1.d-10
    time=10.
  </CHEMSURF>
</SURFACE-MODEL>

<PBR>
  <GEOMETRY>
    reactor = cylindrical
    radius = 0.025
    <SECTION>
      length = 0.05
      wall_temp = 1200
      particle_geometry = spherical
      particle_diameter = 3.79d-03
      porosity = 0.37
      particle_therm_conductivity = 0.3
      area_to_volume_ratio = 400
      gas_chem = y
      surf_chem = y
    </SECTION>
    <WALL>
      wall_thickness = 0.01
      thermal_conductivity_wall = 45
      heat_trans_coeff_outside = 0
    </WALL>
  </GEOMETRY>
  <INITIAL>
    T = 500
    P = 1.0E5
    velocity = 0.1
    <MASSFRAC>
      NO2    0.1
      N2     *
    </MASSFRAC>
  </INITIAL>
  <PROCESS>
    isothermal = y
    adiabatic = n
    mass_transfer = n
    axial_T_profile = y
  </PROCESS>
  <T-PROFILE>
    0.01     1200
    0.02     1300
    0.03     1400
    0.04     1500
    0.05     1600
  </T-PROFILE>
  <SOLVER>
    h=1e-20
    atol = 1e-8
    rtol = 1e-8
  </SOLVER>
  <OUTPUT>
    fileNr=1
    write_molefractions = y
    write_massfractions = n
    write_coverages = n
  </OUTPUT>
</PBR>
```

Working cases: see `examples/pbr/` and `examples/INDEX.md`.
