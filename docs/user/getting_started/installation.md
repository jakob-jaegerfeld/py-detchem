# Installation

## Requirements

- Python **3.12** or newer
- Access to the repository (SSH) for installation from GitHub
- DETCHEM binaries obtained separately (not shipped with this package)

System packages used by optional features (for example Graphviz for reaction-path diagrams) may need to be installed separately on your OS.

## Installation

```shell
pip install "git+ssh://git@github.com:jakob-jaegerfeld/py-detchem.git"
```

For local development (includes pytest and jupyter):

```shell
pip install -e ".[dev]"
```

## Link binaries and activate license

DETCHEM binaries are **not** part of the `py-detchem` package. Request them from [jakob.jaegerfeld@kit.edu](mailto:jakob.jaegerfeld@kit.edu), then point the package at them.

Recommended:

```shell
py-detchem init
```

`init` prompts for:

1. **Binary folder path** — the path to a folder with the DETCHEM binaries. You can still pass the path directly: `py-detchem init /path/to/detchem/binaries`.
2. **License key** (hidden input) — leave empty to skip if DETCHEM has already been run on this machine.

The linked path and (if provided) license key are stored in a user config file (for example `~/.config/py-detchem/config.toml` on Linux). That config survives `pip uninstall` / reinstall.

For other setup commands (`link-binaries`, `activate-license`, and more), see the [CLI](../utils/cli.md).
