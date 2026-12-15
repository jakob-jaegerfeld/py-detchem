"""Resolve the path to a DETCHEM binary executable."""

from __future__ import annotations

import os
from pathlib import Path

from detchem.config import load_config


def get_binary_path(binary_name: str) -> str:
    """
    Resolve ``binary_name`` via env, user config, then in-package ``binaries/``.

    Order:
    1. ``DETCHEM_BINARY_DIR``
    2. ``binary_dir`` in user config (``py-detchem init`` / ``link-binaries``)
    3. In-package ``detchem/binaries/`` (editable / dev installs)
    """
    env_dir = os.environ.get("DETCHEM_BINARY_DIR")
    if env_dir:
        binary_dir = Path(env_dir)
    else:
        configured = load_config().get("binary_dir")
        if configured:
            binary_dir = Path(configured)
        else:
            binary_dir = Path(__file__).resolve().parents[1] / "binaries"

    binary_path = binary_dir / binary_name
    if not binary_path.is_file():
        raise FileNotFoundError(
            f"Binary '{binary_name}' not found at {binary_path}. "
            "Set DETCHEM_BINARY_DIR or run: py-detchem init <dir> "
            "(or py-detchem link-binaries <dir>)."
        )
    return str(binary_path)
