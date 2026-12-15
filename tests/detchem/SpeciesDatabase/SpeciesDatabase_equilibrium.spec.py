from pathlib import Path
import math

from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase

TESTS_DIR = Path(__file__).resolve().parent
GAS_SPECIES = ['CO', 'O2', 'CO2', 'NO2', 'N2O', 'NO', 'N2', 'CH4', 'H2O']
MAJOR_SPECIES = {'N2', 'O2', 'CO2', 'CO'}

mole_fractions = {
    "1": {
        'CO': 0.000000e+00,
        'O2': 2.496314e-03,
        'CO2': 0.000000e+00,
        'NO2': 2.431256e-03,
        'N2O': 3.196802e-06,
        'NO': 0.000000e+00,
        'N2': '*',
    },
    "2": {
        "O2": 0.2,
        "NO2": 0.01,
        "N2O": 0.01,
        "N2": "*",
    },
    "3": {
        'CO': 0.2,
        'O2': 0.1,
        "N2": "*",
    },
    "4": {
        'CO': 0.0,
        'CH4': 0.135,
        'O2': 0.0675,
        'N2': '*',
    }
}


def parse_equil_plt(path: Path) -> dict[str, float]:
    raw = path.read_text()
    _, after_vars = raw.split('VARIABLES', 1)
    header_and_data = after_vars.lstrip(' =\n')
    tokens = header_and_data.split()
    names = []
    values = []
    for token in tokens:
        try:
            values.append(float(token))
            if not names:
                raise ValueError(f'numeric token before variable names in {path}')
        except ValueError:
            if values:
                break
            names.append(token)
    return dict(zip(names, values))


spec_db = SpeciesDatabase(surface_site='Pd(s)')
spec_db.init_from_thermdata((TESTS_DIR / 'equil' / '3' / 'thermdata').read_text())

for case_id, mole_frac in mole_fractions.items():
    eq = spec_db.equilibrium_mole_fractions(
        gas_species=GAS_SPECIES,
        mole_fractions=mole_frac,
        T=298.15,
        p=1e5,
    )
    ref = parse_equil_plt(TESTS_DIR / 'equil' / case_id / 'equil.plt')
    print(f'==== case {case_id} ====')
    for spec in GAS_SPECIES:
        py = eq.get(spec, 0.0)
        detchem = ref.get(f'X{spec}', 0.0)
        print(f'  {spec:4s} py={py:.6e} detchem={detchem:.6e}')
        if spec in MAJOR_SPECIES and detchem > 1e-8:
            rel = abs(py - detchem) / detchem
            assert rel < 1e-5, f'{spec} rel error {rel}'
        else:
            # traces: log-space agreement above the DETCHEM underflow floor
            floor = 1e-16
            assert abs(math.log10(py + floor) - math.log10(detchem + floor)) < 1.0, (
                f'{spec} trace mismatch py={py} detchem={detchem}'
            )
