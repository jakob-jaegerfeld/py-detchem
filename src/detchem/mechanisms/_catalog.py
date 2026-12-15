"""Discover and read packaged surface-mechanism data under mechanisms/data/."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from difflib import get_close_matches
from importlib.resources import files


@dataclass(frozen=True)
class PackContents:
    """Raw files and manifest fields for one packaged surface mechanism."""

    id: str
    surface_name: str
    surface_site: str
    surface_site_density: float
    author: str
    doi: str
    thermdata_content: str
    moldata_content: str
    mechanism_content: str


def list_pack_ids() -> tuple[str, ...]:
    """Return sorted catalog ids (subdirectories of data/ with manifest.toml)."""
    root = files("detchem.mechanisms").joinpath("data")
    if not root.is_dir():
        return ()
    return tuple(
        sorted(
            entry.name
            for entry in root.iterdir()
            if entry.is_dir() and entry.joinpath("manifest.toml").is_file()
        )
    )


def load_pack(mechanism_name: str) -> PackContents:
    """Load packaged mechanism files and manifest for the given catalog id."""
    available_mechanisms = list_pack_ids()
    if mechanism_name not in available_mechanisms:
        closest_mechanisms = get_close_matches(
            mechanism_name, available_mechanisms, n=3, cutoff=0.4
        ) or list(available_mechanisms)
        suggestion = ", ".join(closest_mechanisms) if closest_mechanisms else "(none)"
        raise ValueError(
            f"Unknown packaged mechanism '{mechanism_name}'. Did you mean: {suggestion}"
        )

    pack_dir = files("detchem.mechanisms").joinpath("data").joinpath(mechanism_name)
    manifest = tomllib.loads(pack_dir.joinpath("manifest.toml").read_text(encoding="utf-8"))

    for key in (
        "surface_name",
        "surface_site",
        "surface_site_density",
        "author",
        "doi",
    ):
        if key not in manifest:
            raise ValueError(
                f"Pack '{mechanism_name}' manifest.toml is missing required key: {key}"
            )

    thermdata = str(manifest.get("thermdata", "thermdata"))
    moldata = str(manifest.get("moldata", "moldata"))
    mechanism = str(manifest.get("mechanism", "mechanism"))

    return PackContents(
        id=mechanism_name,
        surface_name=str(manifest["surface_name"]),
        surface_site=str(manifest["surface_site"]),
        surface_site_density=float(manifest["surface_site_density"]),
        author=str(manifest["author"]),
        doi=str(manifest["doi"]),
        thermdata_content=pack_dir.joinpath(thermdata).read_text(encoding="utf-8"),
        moldata_content=pack_dir.joinpath(moldata).read_text(encoding="utf-8"),
        mechanism_content=pack_dir.joinpath(mechanism).read_text(encoding="utf-8"),
    )
