"""Golden tests: BatchParameters → batch.inp vs examples/batch fixtures."""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

from detchem.drivers.Batch import (
    Batch,
    BatchConstQuantity,
    BatchOutputParams,
    BatchParameters,
)

_REPO_ROOT = Path(__file__).resolve().parents[4]
_EXAMPLES = _REPO_ROOT / "examples" / "batch"

_MOLEFRAC_C3 = {"C3H6": 0.996, "CH4": 0.003, "C3H8": 0.001}

_OUTPUT_ALL = BatchOutputParams(
    mole=True,
    concentration=True,
    mole_fraction=True,
    mass_fraction=True,
    dt_out=0.01,
    monitor=1,
)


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
    """Split a tag body into top-level assignments and complete nested tags."""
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

        # assignment or bare line until newline / next tag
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
    """Normalize one ``<TAG>...</TAG>`` block with sorted children."""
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


def _normalize_batch_inp(text: str) -> str:
    """Collapse comments / whitespace / floats; sort BATCH children for compare."""
    cleaned: list[str] = []
    for line in text.splitlines():
        line = _strip_line_comment(line)
        if not line:
            continue
        # Examples use mech.inp; driver emits mechanism.inp — ignore include lines.
        if line.startswith("{include"):
            continue
        cleaned.append(line)

    text = "\n".join(cleaned)
    match = re.search(r"<BATCH\b[^>]*>.*</BATCH>", text, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return _canon_scalars(text)
    return _canonicalize_tag_block(match.group(0))


def _render(parameters: BatchParameters) -> str:
    batch = Batch(parameters=parameters, species_database=MagicMock())
    name, content = batch._render_application_file()
    assert name == "batch.inp"
    assert content.startswith("{include species.inp}\n")
    assert "{include mechanism.inp}" in content
    return content


def _assert_matches_fixture(parameters: BatchParameters, fixture: Path) -> None:
    rendered = _normalize_batch_inp(_render(parameters))
    expected = _normalize_batch_inp(fixture.read_text(encoding="utf-8"))
    assert rendered == expected


def test_manual_example_pT_golden() -> None:
    params = BatchParameters(
        **{
            "solver_id": 0,
            "V/m3": 1.0,
            "A/m2": 1.0,
            "time": 100.0,
            "h": 1.0e-08,
            "hmax": 1.0,
            "rtol": 1.0e-02,
            "atol": 1.0e-09,
            "MOLEFRAC": _MOLEFRAC_C3,
            "P_PROFILE": [
                [0.0, 8000.0],
                [30.0, 10000.0],
                [70.0, 8000.0],
                [100.0, 10000.0],
            ],
            "T_PROFILE": [
                [0.0, 1173.0],
                [50.0, 1273.0],
                [100.0, 1173.0],
            ],
            "OUTPUT": _OUTPUT_ALL,
        }
    )
    _assert_matches_fixture(params, _EXAMPLES / "manual_example_pT" / "batch.inp")


def test_manual_example_V_golden() -> None:
    params = BatchParameters(
        **{
            "solver_id": 1,
            "p/Pa": 8000.0,
            "A/m2": 1.0,
            "time": 100.0,
            "h": 1.0e-08,
            "hmax": 1.0,
            "rtol": 1.0e-03,
            "atol": 1.0e-09,
            "MOLEFRAC": _MOLEFRAC_C3,
            "V_PROFILE": [
                [0.0, 1.5],
                [30.0, 1.0],
                [70.0, 1.5],
                [100.0, 1.0],
            ],
            "CONST_QUANTITY": BatchConstQuantity(
                **{
                    "T/K": 1173.0,
                    "const_quantity": "Q",
                    "surf_thermdata": False,
                }
            ),
            "OUTPUT": _OUTPUT_ALL,
        }
    )
    _assert_matches_fixture(params, _EXAMPLES / "manual_example_V" / "batch.inp")


def test_manual_example_VT_golden() -> None:
    params = BatchParameters(
        **{
            "solver_id": 0,
            "p/Pa": 8000.0,
            "A/m2": 1.0,
            "time": 100.0,
            "h": 1.0e-08,
            "hmax": 1.0,
            "rtol": 1.0e-02,
            "atol": 1.0e-09,
            "MOLEFRAC": _MOLEFRAC_C3,
            "V_PROFILE": [
                [0.0, 1.5],
                [30.0, 1.0],
                [70.0, 1.5],
                [100.0, 1.0],
            ],
            "T_PROFILE": [
                [0.0, 1173.0],
                [50.0, 1273.0],
                [100.0, 1173.0],
            ],
            "OUTPUT": _OUTPUT_ALL,
        }
    )
    _assert_matches_fixture(params, _EXAMPLES / "manual_example_VT" / "batch.inp")


def test_NO_O2_golden() -> None:
    params = BatchParameters(
        **{
            "solver_id": 0,
            "p/Pa": 100000.0,
            "A/m2": 1.0,
            "time": 5.0,
            "h": 1.0e-10,
            "atol": 1.0e-20,
            "rtol": 1.0e-9,
            "MOLEFRAC": {"NO2": 0.1, "N2": "*"},
            "T_PROFILE": [[0.0, 1200.0]],
            "V_PROFILE": [[0.0, 0.001]],
                "OUTPUT": BatchOutputParams(
                    mole=True,
                    concentration=True,
                    mole_fraction=True,
                    mass_fraction=False,
                    dt_out=0.05,
                    monitor=1,
                ),
        }
    )
    _assert_matches_fixture(params, _EXAMPLES / "NO-O2" / "batch.inp")
