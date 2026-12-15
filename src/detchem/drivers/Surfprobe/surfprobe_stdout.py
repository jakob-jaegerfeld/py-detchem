"""Parse DETCHEM SURFPROBE stdout for coverages and surface fluxes."""

from __future__ import annotations

from typing import Dict, Tuple


def parse_surfprobe_stdout(stdout_string: str) -> Tuple[Dict[str, float], Dict[str, float]]:
    """
    Parse Surfprobe stdout for steady coverages and molar surface fluxes.

    Returns
    -------
    rates :
        ``rate_<gas_species>`` → molar flux in mole/(m**2 s) (first Fluxes column).
    coverages :
        Surface species name → coverage fraction from the ``Coverage after`` block.
    """
    lines = stdout_string.splitlines()
    rates: Dict[str, float] = {}
    coverages: Dict[str, float] = {}

    coverage_header_index = -1
    flux_header_index = -1
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if coverage_header_index == -1 and stripped.startswith("Coverage after"):
            coverage_header_index = idx
        if flux_header_index == -1 and stripped.startswith("Fluxes at surface:"):
            flux_header_index = idx

    if coverage_header_index == -1:
        raise ValueError("Could not identify coverage block in surfprobe stdout")
    if flux_header_index == -1:
        raise ValueError("Could not identify fluxes at surface block in surfprobe stdout")

    for line in lines[coverage_header_index + 1 :]:
        cleaned_line = line.strip()
        if cleaned_line == "" or cleaned_line.startswith("Fluxes at surface:"):
            break
        if ":" not in cleaned_line:
            continue
        species_name, value_str = cleaned_line.split(":", 1)
        coverages[species_name.strip()] = float(value_str.strip())

    for line in lines[flux_header_index + 1 :]:
        cleaned_line = line.strip()
        if cleaned_line == "":
            break
        parts = cleaned_line.split()
        if len(parts) >= 2:
            rates[f"rate_{parts[0]}"] = float(parts[1])

    if not coverages:
        raise ValueError("Coverage block found but no coverage values could be parsed")
    if not rates:
        raise ValueError("Fluxes block found but no flux values could be parsed")

    return rates, coverages
