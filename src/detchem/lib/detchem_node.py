"""DETCHEM input-file node tree and stringifier (ported from stringify_IDetchemNode)."""

from __future__ import annotations

from typing import NotRequired, TypedDict

type DetchemPrimitive = str | int | float | bool


class DetchemNode(TypedDict):
    name: NotRequired[str | None]
    value: DetchemPrimitive | list[DetchemNode]


_MAX_INDENT = 10
_INDENTS = ["  " * i for i in range(_MAX_INDENT)]


def stringify_boolean(value: bool) -> str:
    return "y" if value else "n"


def format_value(value: DetchemPrimitive) -> str | int | float:
    if isinstance(value, bool):
        return stringify_boolean(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if isinstance(value, float) and value > 1e6:
            return f"{value:.6e}"
        if isinstance(value, int) and value > 1_000_000:
            return f"{float(value):.6e}"
        return value
    return value


def stringify_detchem_node(
    nodes: DetchemNode | list[DetchemNode],
    indent: int = 0,
) -> str:
    if not isinstance(nodes, list):
        nodes = [nodes]

    pad = _INDENTS[indent] if indent < _MAX_INDENT else "  " * indent
    lines: list[str] = []

    for node in nodes:
        name = node.get("name")
        value = node["value"]

        if isinstance(value, list):
            if not name:
                raise ValueError("Cannot render unnamed tag")

            parts = name.split()
            tag = parts[0]
            open_attrs = " ".join(parts)
            child_pad = _INDENTS[indent] if indent < _MAX_INDENT else "  " * indent
            children = "\n".join(
                stringify_detchem_node(child, indent + 1) for child in value
            )
            lines.append(f"{child_pad}<{open_attrs}>\n{children}\n{child_pad}</{tag}>")
            continue

        if name:
            lines.append(f"{pad}{name} = {format_value(value)}")
        else:
            lines.append(f"{pad}{value}")

    return "\n".join(lines)
