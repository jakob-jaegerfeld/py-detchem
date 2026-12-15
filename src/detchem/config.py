"""User-level py-detchem config (binary_dir, license_key). Survives pip reinstall."""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

# Driver binaries we expect under binary_dir (warn if missing; need ≥1 unless force).
KNOWN_BINARIES = (
    "equil",
    "batch",
    "channel",
    "pbr",
    "surfprobe",
    "adiabat",
    "cstr",
    "pfr",
    "plug",
    "monolith_channel",
    "monolith_plug",
    "stagnation",
    "gasprobe",
)


def config_path() -> Path:
    override = os.environ.get("PY_DETCHEM_CONFIG_DIR")
    if override:
        return Path(override) / "config.toml"
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "py-detchem" / "config.toml"


def load_config() -> dict:
    path = config_path()
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        data = tomllib.load(f)
    return data if isinstance(data, dict) else {}


def save_config(data: dict) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for key, value in data.items():
        if isinstance(value, bool):
            lines.append(f"{key} = {'true' if value else 'false'}")
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            lines.append(f"{key} = {value}")
        else:
            escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'{key} = "{escaped}"')
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return path


def link_binaries(directory: str | Path, *, force: bool = False) -> Path:
    binary_dir = Path(directory).expanduser().resolve()
    if not binary_dir.is_dir():
        raise FileNotFoundError(f"Binary directory does not exist: {binary_dir}")

    found = [name for name in KNOWN_BINARIES if (binary_dir / name).is_file()]
    missing = [name for name in KNOWN_BINARIES if name not in found]
    if not found and not force:
        raise FileNotFoundError(
            f"No known DETCHEM binaries found in {binary_dir}. "
            "Pass force=True / --force to link anyway."
        )
    if missing:
        print(f"Warning: missing binaries in {binary_dir}: {', '.join(missing)}")

    data = load_config()
    data["binary_dir"] = str(binary_dir)
    return save_config(data)


def unlink_binaries() -> None:
    data = load_config()
    data.pop("binary_dir", None)
    if data:
        save_config(data)
    else:
        path = config_path()
        if path.is_file():
            path.unlink()
