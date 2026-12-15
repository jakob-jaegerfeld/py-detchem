# DETCHEMPBR output

Output is controlled by `<OUTPUT>`. Filenames use a five-digit extension from `fileNr` (default `1`, e.g. `00001`).

## Files

| file | enabled by | notes |
| --- | --- | --- |
| `PBR-molefracs#####.plt` | `write_molefractions=y` | Example: `PBR-molefracs00001.plt`. |
| `PBR-massfracs#####.plt` | `write_massfractions=y` | Example: `PBR-massfracs00001.plt`. |
| `PBR-coverages#####.plt` | `write_coverages=y` | Example: `PBR-coverages00001.plt`. |
| `PBR-concentrations#####.plt` | `write_concentrations=y` | Concentrations (prefix `c_`). |
| `PBR-transfer-coeff#####.plt` | `write_transfer_coeff=y` | U, hw, Nuw, hfs, kfs, krs, … |
| `PBR-flow-number#####.plt` | `write_flow_number=y` | Re, Ret, Sc, Peam, Bo. |
| `PBR#####.plt` | — | Manual mentions primary Tecplot profile; examples primarily ship the typed files above. |
| ROP / integrated CSV | `<REACTION-FLOW>` | `PBR-ROP-*.plt`, integrated reaction-flow CSV (not in current examples). |

## Mole / mass / concentration columns (left → right)

1. axial length `z` [m]
2. gas temperature `Tf` [K]
3. solid/surface temperature `Ts` [K]
4. pressure `P` [Pa]
5. residence time `τ` [s]
6. velocity `u` [m/s]
7. density `ρ` [kg/m³]
8. mass flow `ṁ` [kg/s]
9. volumetric flow `v̇` [m³/s]
10. molar flow `Ḟ` [mol/s]
11. average molecular weight `Meff` [kg/mol]
12. species columns: `X_*` (mole), `Y_*` (mass), or `c_*` (concentration)

## Screen

Integration progress: axial distance [m] and temperature [K]. Ends with `PBR finish successfully` on success.
