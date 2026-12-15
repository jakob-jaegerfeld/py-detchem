# Packaged Mechanisms

`py-detchem` ships with a number of surface mechanisms that can be loaded without managing file paths.

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

# See all available mechanisms
print(SurfaceMechanism.list()) 

# Load a mechanism
mech = SurfaceMechanism.load("NH3_Ni_2011")
spec_db = mech.species_database

# Print metadata
print(mech.metadata)

# Channel(..., species_database=mech.species_database, surface=mech.as_surface_dict())
```

## Surface mechanisms

| Mechanism | Description | Metal & Surface Site & Site Density | Publication | DOI |
|---|---|---|---|---|
| `CH4_O2_Pt_1996` | Catalytic combustion of hydrogen, carbon monoxide, and methane on platinum. | `Pt` / `_Pt_`, $2.72\times10^{-9}$ mol/cm² | O. Deutschmann, R. Schmidt, F. Behrendt, et al. *Proc. Combust. Inst.* 26 (1996) 1747–1754. | [10.1016/S0082-0784(96)80400-0](https://doi.org/10.1016/S0082-0784(96)80400-0) |
| `CH4_reforming_Ni_2015` | Catalytic oxidation and steam/dry reforming of methane over nickel. | `Ni` / `(Ni)`, $2.66\times10^{-9}$ mol/cm² | K. Herrera Delgado, H. Stotz, L. Maier, et al. *Catalysts* 5 (2015) 871–904. | [10.3390/catal5020871](https://doi.org/10.3390/catal5020871) |
| `CH4_reforming_Rh_2013` | Catalytic oxidation and steam/dry reforming of methane over rhodium. | `Rh` / `Rh(s)`, $2.72\times10^{-9}$ mol/cm² | C. Karakaya, L. Maier, O. Deutschmann. *Int. J. Chem. Kinet.* 48 (2016) 144–160. | [10.1002/kin.20980](https://doi.org/10.1002/kin.20980) |
| `CO_Methanation_over_Ni` | Catalytic methanation of carbon monoxide and carbon dioxide over nickel. | `Ni` / `Ni`, $2.6\times10^{-9}$ mol/cm² | D. Schmider, L. Maier, O. Deutschmann. *Ind. Eng. Chem. Res.* (2021). | [10.1021/acs.iecr.1c00389](https://doi.org/10.1021/acs.iecr.1c00389) |
| `H2_O2_Pd_1996` | Catalytic combustion of hydrogen on palladium. | `Pd` / `_Pd_`, $1.55\times10^{-9}$ mol/cm² | O. Deutschmann, R. Schmidt, F. Behrendt, et al. *Proc. Combust. Inst.* 26 (1996) 1747–1754. | [10.1016/S0082-0784(96)80400-0](https://doi.org/10.1016/S0082-0784(96)80400-0) |
| `NH3_Ni_2011` | NH₃ decomposition over nickel. | `Ni` / `NI(s)`, $2.66\times10^{-9}$ mol/cm² | S. Appari, V.M. Janardhanan, S. Jayanti, et al. *Chem. Eng. Sci.* 66 (2011) 5184–5191. | [10.1016/j.ces.2011.07.007](https://doi.org/10.1016/j.ces.2011.07.007) |

## Gas phase mechanisms

!!! note
    Gas phase mechanisms cannot be used in the current state of `py-detchem`.
