"""DETCHEMEQUIL post-run output loaders."""

from __future__ import annotations

from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath


class EquilOutput(OutputResources):
    csv_definitions: dict[str, ParseCSVParams] = {
        "equil.plt": {
            "delimiter": r"\s+",
            "skiprows": [0, 1],
        },
    }

    @property
    def equil(self) -> IParsedCSV:
        key = "equil.plt"
        parse_csv_defintion: ParseCSVParamsWithPath = self._add_path_csv_definition(
            key, self.csv_definitions[key]
        )
        return self._load_csv(key, parse_csv_defintion)

    def __repr__(self) -> str:
        return f"ChannelOutput(available={list(['self.available_outputs'])})"
