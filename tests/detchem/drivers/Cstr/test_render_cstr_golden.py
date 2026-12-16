"""Golden tests: CstrParameters → cstr.inp vs examples/cstr fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.Cstr import (
    ChemsurfParams,
    Cstr,
    CstrCascadeParams,
    CstrInitial,
    CstrInlet,
    CstrParameters,
    SurfaceModelParameters,
)
from detchem.drivers.Cstr.render_cstr import parameters_to_application_nodes
from detchem.lib.detchem_node import stringify_detchem_node

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "cstr"


def _strip_line_comment(line: str) -> str:
    for sep in ("#", "!"):
        if sep in line:
            line = line[: line.index(sep)]
    return line.strip()


def _canon_scalars(text: str) -> str:
    text = re.sub(r"\s*=\s*", "=", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(\d+\.?\d*)[dD]([+-]?\d+)", r"\1e\2", text)
    text = re.sub(r"(?<![\d.])\.(\d+)", r"0.\1", text)

    def _canon_float_token(match: re.Match[str]) -> str:
        return format(float(match.group(0)), ".15g")

    text = re.sub(
        r"(?<![\w./\[])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?(?![\w./\]])",
        _canon_float_token,
        text,
    )
    return text.strip()


def _split_top_level_items(body: str) -> list[str]:
    items: list[str] = []
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i].isspace():
            i += 1
        if i >= n:
            break
        if body.startswith("</", i):
            break
        if body[i] == "<":
            close = body.find(">", i)
            if close < 0:
                raise ValueError(f"Unclosed tag open at {i}: {body[i:i+40]!r}")
            tag = body[i + 1 : close].split()[0]
            end_tag = f"</{tag}>"
            end = body.find(end_tag, close)
            if end < 0:
                raise ValueError(f"Missing {end_tag}")
            items.append(body[i : end + len(end_tag)].strip())
            i = end + len(end_tag)
            continue

        j = i
        while j < n and body[j] not in "\n<":
            j += 1
        chunk = body[i:j].strip()
        if chunk:
            items.append(chunk)
        i = j
    return items


def _item_sort_key(item: str) -> str:
    item = item.strip()
    if item.startswith("<"):
        close = item.find(">")
        return item[1:close].split()[0].upper()
    if "=" in item:
        return item.split("=", 1)[0].strip().lower()
    return item.lower()


def _canonicalize_tag_block(block: str) -> str:
    block = block.strip()
    open_end = block.find(">")
    close_start = block.rfind("</")
    if open_end < 0 or close_start < 0:
        return _canon_scalars(block)

    open_attrs = block[1:open_end].strip()
    tag = open_attrs.split()[0]
    inner = block[open_end + 1 : close_start]
    children = _split_top_level_items(inner)
    canon_children = sorted(
        (_canonicalize_item(child) for child in children),
        key=_item_sort_key,
    )
    joined = " ".join(c for c in canon_children if c)
    return _canon_scalars(f"<{open_attrs}> {joined} </{tag}>")


def _canonicalize_item(item: str) -> str:
    item = item.strip()
    if item.startswith("<"):
        return _canonicalize_tag_block(item)
    return _canon_scalars(item)


def _normalize_cstr_inp(text: str) -> str:
    cleaned: list[str] = []
    for line in text.splitlines():
        line = _strip_line_comment(line)
        if not line:
            continue
        if line.startswith("{include"):
            continue
        cleaned.append(line)

    text = "\n".join(cleaned)
    parts: list[str] = []
    for tag in ("SURFACE-MODEL", "CSTR"):
        match = re.search(
            rf"<{tag}\b[^>]*>.*</{tag}>", text, flags=re.IGNORECASE | re.DOTALL
        )
        if match:
            parts.append(_canonicalize_tag_block(match.group(0)))
    if parts:
        return " ".join(parts)
    return _canon_scalars(text)


def _render(parameters: CstrParameters) -> str:
    cstr = Cstr(parameters=parameters, species_database=MagicMock())
    name, content = cstr._render_application_file()
    assert name == "cstr.inp"
    assert content.startswith("{include species.inp}\n")
    assert "{include mechanism.inp}" in content
    return content


def _assert_matches_fixture(parameters: CstrParameters, fixture: Path) -> None:
    rendered = _normalize_cstr_inp(_render(parameters))
    expected = _normalize_cstr_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected


def test_manual_example_golden() -> None:
    params = CstrParameters(
        INITIAL=CstrInitial(T=1200.0, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        INLET=CstrInlet(T=1200.0, Vflux=0.01, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
        time=100.0,
        **{"p/Pa": 100000.0},
        volume=1.0,
        surface=1.0,
        isothermal=False,
        fileNr=1,
        dt_out=0.05,
        ini_surf=False,
        surface_model=SurfaceModelParameters(chemsurf=ChemsurfParams(time=1.0)),
    )
    _assert_matches_fixture(params, _EXAMPLES / "manual_example" / "cstr.inp")


def test_cascade_renders_nested_block() -> None:
    params = CstrParameters(
        INITIAL=CstrInitial(T=1200.0, MOLEFRAC={"N2": "*"}),
        INLET=CstrInlet(T=1200.0, Vflux=0.01, MOLEFRAC={"N2": "*"}),
        time=10.0,
        CASCADE=CstrCascadeParams(nsect=10, aspect=1.0, reset_coverage=False),
    )
    body = stringify_detchem_node(parameters_to_application_nodes(params))
    assert "<CASCADE>" in body
    assert "nsect = 10" in body
    assert "aspect = 1" in body or "aspect = 1.0" in body
    assert "reset_coverage = n" in body
