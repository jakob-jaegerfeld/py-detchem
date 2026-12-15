from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Literal, TypedDict, overload

# TypedDict defining what paths you expect on input
class StdPaths(TypedDict, total=False):
    stdout: str | Path
    stderr: str | Path


class StdResources(Mapping[str, str]):
    def __init__(self, paths: StdPaths):
        self._paths: dict[str, Path] = {k: Path(v) for k, v in paths.items() if v is not None}
        self._cache: dict[str, str] = {}

    # --- Overloads give IDEs full autocomplete and type safety ---
    @overload
    def __getitem__(self, key: Literal["stdout"]) -> str: ...
    @overload
    def __getitem__(self, key: Literal["stderr"]) -> str: ...
    @overload
    def __getitem__(self, key: str) -> str: ...

    def __getitem__(self, key: str) -> str:
        if key not in ("stdout", "stderr"):
            raise KeyError(key)
        if key not in self._paths:
            raise KeyError(f"'{key}' path was not defined.")

        if key not in self._cache:
            self._cache[key] = self._paths[key].read_text(encoding="utf-8")

        return self._cache[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._paths)

    def __len__(self) -> int:
        return len(self._paths)

    def __repr__(self) -> str:
        return f"StdResources({list(self._paths.keys())})"


if __name__ == "__main___":
    logs = StdResources()
    logs.keys()