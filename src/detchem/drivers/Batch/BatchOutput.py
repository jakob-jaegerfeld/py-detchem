"""DETCHEMBATCH post-run output loaders."""

from __future__ import annotations

import numpy as np

from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath

# Default fileNr=1 → ``batch_*_001.plt`` (matches SCHEMA / examples).
_BATCH_PLT_KWARGS: ParseCSVParams = {
    "delimiter": r"\s+",
    "skiprows": [0, 1],
}


class BatchOutput(OutputResources):
    """Lazy loaders for DETCHEMBATCH ``batch_{n,c,x,y}_001.plt`` files."""

    csv_definitions: dict[str, ParseCSVParams] = {
        "batch_n_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_c_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_x_001.plt": dict(_BATCH_PLT_KWARGS),
        "batch_y_001.plt": dict(_BATCH_PLT_KWARGS),
    }

    def _plt(self, key: str) -> IParsedCSV:
        parse_csv_definition: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_definition)

    @property
    def moles(self) -> IParsedCSV:
        return self._plt("batch_n_001.plt")

    @property
    def concentrations(self) -> IParsedCSV:
        return self._plt("batch_c_001.plt")

    @property
    def mole_fractions(self) -> IParsedCSV:
        return self._plt("batch_x_001.plt")

    @property
    def mass_fractions(self) -> IParsedCSV:
        return self._plt("batch_y_001.plt")

    @property
    def conversions(self) -> IParsedCSV:
        """Gas-phase species conversions versus time from moles amounts ``n``.

        Uses absolute moles from ``batch_n``, restricted to gas species listed as
        ``x*`` in ``batch_x`` (surface ``cov*`` columns are excluded)::

            conversion(t) = 1 - n(t) / n(t_0)

        Result columns use bare gas names (``CO``, not ``nCO`` / ``xCO``).
        Reference is the first output row. Species with zero initial moles are
        reported as ``0.0``. Requires both ``moles`` and ``mole_fraction`` outputs.
        """
        moles_output = self.moles
        if moles_output is None:
            raise ValueError("moles CSV not loaded; cannot compute conversion.")

        mole_fractions_output = self.mole_fractions
        if mole_fractions_output is None:
            raise ValueError("mole_fraction CSV not loaded; cannot compute conversion.")

        species_names = [col[1:] for col in mole_fractions_output.dtype.names if col.startswith("x")]
        if not species_names:
            raise ValueError(
                "mole_fraction has no gas-phase x* columns; cannot compute conversion."
            )

        dtype = np.dtype([("time", np.float64)] + [(name, np.float64) for name in species_names])
        result = np.empty(len(moles_output), dtype=dtype)
        # Add time column
        result["time"] = moles_output["time"]

        # Calculate conversion based on total moles
        for name in species_names:
            mole_col = f"n{name}"
            if mole_col not in moles_output.dtype.names:
                raise ValueError(
                    f"moles is missing column {mole_col!r} for gas species {name!r}."
                )
            n = np.asarray(moles_output[mole_col], dtype=float)
            n_0 = float(n[0])
            if n_0 == 0.0:
                result[name] = 0.0
            else:
                result[name] = 1.0 - n / n_0

        return result

    def __repr__(self) -> str:
        return f"BatchOutput(cwd={self._cwd!r})"
