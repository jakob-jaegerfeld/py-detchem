from detchem.lib.parse_csv import parse_csv
import pandas as pd
import os

def test_parse_csv() -> None:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    fixtures_dir = os.path.join(current_dir, 'fixtures')
    outg_file_path = os.path.join(fixtures_dir, 'outg001.plt')

    parsed_csv = parse_csv(
        file_path=outg_file_path,
        delimiter=r'\s+',
        skiprows=[0, 1, 3],
    )
    assert parsed_csv.dtype.names is not None

    # Should parse into a df
    df = pd.DataFrame(parsed_csv)

    assert list(df.columns) == ["z","r","T","u","v","rho","pdyn","XO2","XCO","XCO2","XH2","XH2O","XNO","XCH4","XNO2","XN2O","XNH3","XN2"]
    assert len(df) == 58

