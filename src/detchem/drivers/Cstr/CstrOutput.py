"""DETCHEMCSTR post-run output loaders."""

from __future__ import annotations

import os
import re
from glob import glob

from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath

_CSTR_PLT_KWARGS: ParseCSVParams = {
    "delimiter": r"\s+",
    "skiprows": [0, 1],
}

_PLT_NAME_RE = re.compile(r"^cstr(\d+)\.plt$", re.IGNORECASE)


class CstrOutput(OutputResources):
    """Lazy loaders for DETCHEMCSTR ``cstr***.plt`` and optional ``cascade.txt``."""

    csv_definitions: dict[str, ParseCSVParams] = {
        "cstr001.plt": dict(_CSTR_PLT_KWARGS),
        "cascade.txt": {"delimiter": "\t"},
    }

    def _plt(self, file_name: str) -> IParsedCSV:
        parse_params = self.csv_definitions.get(file_name, dict(_CSTR_PLT_KWARGS))
        parse_csv_definition: ParseCSVParamsWithPath = self._add_path_csv_definition(
            file_name, parse_params
        )
        return self._load_csv(file_name, parse_csv_definition)

    @property
    def cstr(self) -> IParsedCSV:
        """Primary (or first cascade section) series ``cstr001.plt``."""
        return self._plt("cstr001.plt")

    def section(self, index: int) -> IParsedCSV:
        """Load ``cstr{index:03d}.plt`` (1-based section / fileNr index)."""
        if index < 1:
            raise ValueError(f"section index must be >= 1, got {index}")
        return self._plt(f"cstr{index:03d}.plt")

    @property
    def sections(self) -> dict[int, IParsedCSV]:
        """All ``cstrNNN.plt`` files in the run directory, keyed by file number."""
        cache_key = "_sections"
        if cache_key not in self._cache:
            found: dict[int, IParsedCSV] = {}
            for path in sorted(glob(os.path.join(self._cwd, "cstr*.plt"))):
                name = os.path.basename(path)
                match = _PLT_NAME_RE.match(name)
                if not match:
                    continue
                n = int(match.group(1))
                found[n] = self._plt(name)
            self._cache[cache_key] = found  # type: ignore[assignment]
        return self._cache[cache_key]  # type: ignore[return-value]

    @property
    def cascade(self) -> IParsedCSV:
        """Parse ``cascade.txt`` (``num``, ``relative position``)."""
        parse_csv_definition = self._add_path_csv_definition(
            "cascade.txt", self.csv_definitions["cascade.txt"]
        )
        return self._load_csv("cascade.txt", parse_csv_definition)
