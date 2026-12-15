"""Public utilities."""

from typing import Any

__all__ = ["run_multiple"]


def __getattr__(name: str) -> Any:
    if name == "run_multiple":
        from detchem.drivers.utils.run_multiple import run_multiple

        return run_multiple
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
