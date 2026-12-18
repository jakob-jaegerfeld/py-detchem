"""DETCHEMPBR post-run output loaders."""

from __future__ import annotations

import numpy as np

from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath


class PBROutput(OutputResources):
    """Load DETCHEMPBR Tecplot ``.plt`` outputs (fileNr default 1 → ``00001``)."""

    csv_definitions: dict[str, ParseCSVParams] = {
        "PBR-molefracs00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-massfracs00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-coverages00001.plt": {
            "delimiter": r"\s+",
            # TITLE/VARIABLES preamble + ZONE line (header is the VARIABLES list).
            "skiprows": [0, 1, 2, 4],
        },
        "PBR-transfer-coeff00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-flow-number00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
        "PBR-concentrations00001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
    }

    def _plt(self, key: str) -> IParsedCSV:
        parse_csv_definition: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_definition)

    @property
    def molefracs(self) -> IParsedCSV:
        return self._plt("PBR-molefracs00001.plt")

    @property
    def massfracs(self) -> IParsedCSV:
        return self._plt("PBR-massfracs00001.plt")

    @property
    def coverages(self) -> IParsedCSV:
        return self._plt("PBR-coverages00001.plt")

    @property
    def transfer_coeff(self) -> IParsedCSV:
        return self._plt("PBR-transfer-coeff00001.plt")

    @property
    def flow_number(self) -> IParsedCSV:
        return self._plt("PBR-flow-number00001.plt")

    @property
    def concentrations(self) -> IParsedCSV:
        return self._plt("PBR-concentrations00001.plt")

    @property
    def conversions(self) -> IParsedCSV:
        """Species conversion along the bed from molar flows ``fdot * X``.

        Uses the 1D ``PBR-molefracs`` profile (no radial integration). For each
        mole-fraction column ``X*``::

            n_dot(z) = fdot(z) * X(z)
            conversion(z) = 1 - n_dot(z) / n_dot(z_in)

        Inlet is the first axial station. Species with zero inlet molar flow are
        reported as ``0.0``.
        """
        molefracs = self.molefracs
        if molefracs is None:
            raise ValueError("molefracs CSV not loaded; cannot compute conversion.")
        if "fdot" not in molefracs.dtype.names:
            raise ValueError("molefracs has no 'fdot' column; cannot compute conversion.")

        species_columns = [col for col in molefracs.dtype.names if col.startswith("X")]
        if not species_columns:
            raise ValueError("molefracs has no species columns; cannot compute conversion.")

        dtype = np.dtype([("z", np.float64)] + [(spec, np.float64) for spec in species_columns])
        result = np.empty(len(molefracs), dtype=dtype)
        result["z"] = molefracs["z"]

        fdot = np.asarray(molefracs["fdot"], dtype=float)
        fdot_in = float(fdot[0])

        for col in species_columns:
            x = np.asarray(molefracs[col], dtype=float)
            n_dot_in = fdot_in * float(x[0])
            if n_dot_in == 0.0:
                result[col] = 0.0
            else:
                result[col] = 1.0 - (fdot * x) / n_dot_in

        return result

    def __repr__(self) -> str:
        return f"PBROutput(cwd={self.cwd!r})"
