# CLI

Technical API reference for the py-detchem command-line interface.

## Overview

The CLI wraps setup and maintenance commands (linking DETCHEM binaries and license helpers). Entry point: console script `py-detchem` → `detchem.cli:main`. Usage examples live under the Utils guide.

## Public API

| Symbol | Role |
| --- | --- |
| `py-detchem` | Installed console script |
| `detchem.cli.main(argv=None)` | Programmatic entry (defaults to `sys.argv[1:]`) |

| Command | Role |
| --- | --- |
| *(no subcommand)* | Print help and exit 0 |
| `init` | Link binaries and activate a license key |
| `link-binaries` | Point py-detchem at a DETCHEM binary directory |
| `activate-license` | Activate a license using an already linked binary |
| `show-binaries` | Show resolved binary directory and license status |
| `unlink-binaries` | Remove `binary_dir` from the user config |

```bash
py-detchem --help
py-detchem show-binaries
```

## Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `main.argv` | `list[str] \| None` | `None` → `sys.argv[1:]` | Argument vector when calling `main` from Python. |
| `init.directory` | `str \| None` | `None` (prompt if TTY) | Directory containing DETCHEM binaries. |
| `init.--force` | flag | off | Link even if no known binaries are found. |
| `init.--license-key` | `str \| None` | `None` | License key for non-interactive activation. |
| `link-binaries.directory` | `str` | *(required)* | Directory containing DETCHEM binaries. |
| `link-binaries.--force` | flag | off | Link even if no known binaries are found. |
| `activate-license.--license-key` | `str \| None` | `None` | License key (non-interactive; else prompt / env). |
| `DETCHEM_BINARY_DIR` | env `str` | — | Override configured binary directory (`show-binaries`). |
| `DETCHEM_LICENSE_KEY` | env `str` | — | Non-interactive license key. |
| `PY_DETCHEM_CONFIG_DIR` | env `str` | — | Override user config directory. |

`init` links binaries then activates a license via the first known binary found. `show-binaries` and `unlink-binaries` take no positional arguments or flags.

## Running

```bash
py-detchem link-binaries /path/to/detchem/bin --force
py-detchem activate-license --license-key YOUR_KEY
py-detchem show-binaries
```

```python
from detchem.cli import main

main(["show-binaries"])
```

## Related

- [CLI](../utils/cli.md) — usage guide
- [Installation](../getting_started/installation.md) — install and first-time setup
