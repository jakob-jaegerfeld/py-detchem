# CLI

`py-detchem` includes a small command-line tool to point the package at your DETCHEM binaries and manage the license. List all commands with:

```shell
py-detchem --help
```

Settings are stored in a user config file (for example `~/.config/py-detchem/config.toml` on Linux) and survive package reinstalls.

## First-time setup

After installing the Python package and obtaining the DETCHEM binaries (see [Installation](../getting_started/installation.md)), run:

```shell
py-detchem init
```

This links the binary folder and optionally activates a license key in one step. You can also pass the folder path directly:

```shell
py-detchem init /path/to/detchem/binaries
```

## Commands

### `link-binaries`

Store only the path to the DETCHEM binary folder (no license step):

```shell
py-detchem link-binaries /path/to/detchem/binaries
```

### `activate-license`

Activate or re-activate a DETCHEM license using an already linked binary:

```shell
py-detchem activate-license
```

### `show-binaries`

Print the config location, the resolved binary directory, and whether a license key is set:

```shell
py-detchem show-binaries
```

### `unlink-binaries`

Remove the stored binary directory from the config:

```shell
py-detchem unlink-binaries
```

## Environment overrides

For CI or HPC jobs you can override config without editing files:

| Variable | Effect |
|----------|--------|
| `DETCHEM_BINARY_DIR` | Binary directory |
| `DETCHEM_LICENSE_KEY` | License key |
| `PY_DETCHEM_CONFIG_DIR` | Directory for `config.toml` (tests / isolation) |
