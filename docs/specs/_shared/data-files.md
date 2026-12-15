# Thermodynamic and molecular data files

Manual §3.2–3.3. These files sit in the run directory unless overridden with `{thermdata …}` / `{moldata …}` before `<SPECIES>`.

## thermdata

**Default names:** `thermdata` or `thermdata.txt`.

NASA-style polynomials (two temperature intervals). Coefficients relate to manual eq. 2.13, 2.16, 2.17. Used for equilibrium, reverse rates, and reaction enthalpies. Reversible gas reactions need consistent data; surface species not in reversible steps may use **dummy zeros**.

### Line 1 (per species)

| field | format | notes |
| --- | --- | --- |
| species name | 8 chars | `(A8)` |
| comment | 16 chars | optional |
| atom composition | 4× `(A5)` | element symbol + count in fixed slots (equil also documents columns 25, 30, 35, 40 for up to four elements) |
| phase/type | 3 cols | not evaluated in current version |
| `Tlow`, `Thigh` | `E10.0` | interval bounds |
| `Tjump` | `E8.0` | default 1000 K if omitted |

Example first line:

```text
H2 J 3/77 H 2 0 0 0G 300.000 5000.000
```

### Lines 2–4

Coefficients `a1`…`a7` for **upper** interval (first seven values), then **lower** interval (next seven). Layout: `5(E15.8)` per line.

Dummy surface example (all zeros) is valid when thermo is unused.

## moldata

**Default names:** `moldata` or `moldata.txt`.

Lennard-Jones and transport parameters for **gas-phase** species. Required for codes that compute transport; **missing entries error** those runs. Pure equilibrium may only **warn**.

Whitespace-separated fields (not fixed columns); text beyond column 80 is ignored.

| field | meaning |
| --- | --- |
| species symbol | name |
| geometry index | `0` atom, `1` linear, `2` nonlinear |
| ε/kB | K |
| σ | Å |
| dipole μ | Debye |
| polarizability α | Å³ |
| Zrot | rotational relaxation number at 298 K |
| comment | optional |

**Compatibility:** an extra numeric column between geometry and ε/kB (legacy molar mass) is **ignored** when six numbers are given instead of five.

Example:

```text
H2 1 38.000 2.920 0.000 0.790 280.000 Wa.(82)
```
