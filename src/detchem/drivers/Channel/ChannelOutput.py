"""DETCHEMCHANNEL post-run output loaders."""

from __future__ import annotations

import collections
import os

import numpy as np

from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath



class ChannelOutput(OutputResources):
    csv_definitions: dict[str, ParseCSVParams] = {
        "outg001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1, 3],
        },
        "outs001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1, 3],
        },
        "outflux001.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
    }

    @property
    def outg(self) -> IParsedCSV:
        key = "outg001.plt"
        parse_csv_defintion: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_defintion)

    @property
    def outs(self) -> IParsedCSV:
        key = "outs001.plt"
        parse_csv_defintion: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_defintion)

    @property
    def outflux(self) -> IParsedCSV:
        key = "outflux001.plt"
        parse_csv_defintion: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_defintion)

    @property
    def rates(self) -> IParsedCSV:
        """Return axial stations as a structured array (``z``, reactions, ``eta``)."""
        file_name = "rates.txt"
        if file_name not in self._cache:
            rates_path = os.path.join(self._cwd, file_name)
            parsed_data: collections.defaultdict[str, list[float]] = collections.defaultdict(list)
            with open(rates_path, "r", encoding="utf-8", errors="replace") as file:
                for line in file:
                    line = line.strip()
                    if not line or "," not in line:
                        continue
                    key, value_str = line.split(",", 1)
                    key = key.strip()
                    try:
                        parsed_data[key].append(float(value_str.strip()))
                    except ValueError:
                        print(f"Warning: Could not parse value on line: {line}")

            # transform into np.ndarray
            columns = list(parsed_data.keys())
            n_rows = len(parsed_data[columns[0]])
            dtype = np.dtype([(col, np.float64) for col in columns])
            arr = np.empty(n_rows, dtype=dtype)
            for col in columns:
                arr[col] = parsed_data[col]
            self._cache[file_name] = arr

        return self._cache[file_name]

    @property
    def conversion(self) -> IParsedCSV:
        outg = self.outg
        if outg is None:
            raise ValueError("outg CSV not loaded; cannot compute conversion.")

        # Find z values and species columns
        z_vals = np.unique(outg["z"])
        species_columns = [col for col in outg.dtype.names if col.startswith("X")]

        # Create the structured array for conversion results
        dtype = np.dtype([("z", np.float64)] + [(spec, np.float64) for spec in species_columns])
        result = np.empty(len(z_vals), dtype=dtype)
        result["z"] = z_vals

        # Get radially resolved inlet profile for radius, gas velocity and temperature
        z_in_idx = np.where(outg["z"] == z_vals[0])[0]
        r_in, u_in, T_in = (
            outg["r"][z_in_idx],
            outg["u"][z_in_idx],
            outg["T"][z_in_idx],
        )

        denominators = {
            spec: np.trapezoid((u_in * outg[spec][z_in_idx] / T_in) * r_in, r_in)
            for spec in species_columns
        }

        # Integrate radial profiles for each z
        for i, z in enumerate(z_vals):
            z_idx = np.where(outg["z"] == z)[0]
            r_z, u_z, T_z = outg["r"][z_idx], outg["u"][z_idx], outg["T"][z_idx]

            for col in species_columns:
                den = denominators[col]
                if den == 0:
                    result[col][i] = 0.0
                else:
                    num = np.trapezoid(
                        (u_z * outg[col][z_idx] / T_z) * r_z, r_z
                    )
                    result[col][i] = 1.0 - (num / den)

        return result

    def __repr__(self) -> str:
        return f"ChannelOutput(available={list(['self.available_outputs'])})"
