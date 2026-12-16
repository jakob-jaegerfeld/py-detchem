"""DETCHEMSURFPROBE post-run output loaders."""

from __future__ import annotations

import os

from detchem.DETCHEM_GLOBALS import STDOUT_FILE_NAME
from detchem.drivers.Surfprobe.surfprobe_stdout import parse_surfprobe_stdout
from detchem.drivers.utils.OutputResources import OutputResources


class SurfprobeOutput(OutputResources):
    """Post-process Surfprobe screen output (no CSV / Tecplot profile)."""

    def __init__(self, cwd: str):
        super().__init__(cwd)
        self._coverages_cache: dict[str, float] | None = None
        self._surface_fluxes_cache: dict[str, float] | None = None

    def _load_coverages(self) -> dict[str, float]:
        if self._coverages_cache is None:
            stdout_path = os.path.join(self._cwd, STDOUT_FILE_NAME)
            with open(stdout_path, "r", encoding="utf-8", errors="replace") as handle:
                _rates, coverages = parse_surfprobe_stdout(handle.read())
            self._coverages_cache = coverages
        return self._coverages_cache

    @property
    def coverages(self) -> dict[str, float]:
        """Steady surface coverages from the ``Coverage after`` stdout block."""
        return self._load_coverages()

    @property
    def surface_fluxes(self) -> dict[str, float]:
        if self._surface_fluxes_cache is None:
            stdout_path = os.path.join(self._cwd, STDOUT_FILE_NAME)
            with open(stdout_path, "r", encoding="utf-8", errors="replace") as handle:
                rates, _coverages = parse_surfprobe_stdout(handle.read())
            self._surface_fluxes_cache = rates
        return self._surface_fluxes_cache

    def __repr__(self) -> str:
        return "SurfprobeOutput(available=['coverages'])"
