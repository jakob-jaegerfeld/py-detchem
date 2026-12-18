"""Map SurfprobeParameters-shaped dicts to DetchemNode trees for surfprobe.inp."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from detchem.drivers.shared.render_surface_model import maybe_render_surface_model
from detchem.lib.detchem_node import DetchemNode

_SURFPROBE_KEY_ORDER = (
    "T",
    "p",
    "molefracs",
    "massfracs",
    "surface",
)

_SURFPROBE_ROOT_META = frozenset({"surface_model"})


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build optional SURFACE-MODEL + SURFPROBE from a parameters dict."""
    nodes: list[DetchemNode] = []

    surface_node = maybe_render_surface_model(parameters)
    if surface_node is not None:
        nodes.append(surface_node)

    surfprobe: list[DetchemNode] = []
    known = set(_SURFPROBE_KEY_ORDER)

    for key in _SURFPROBE_KEY_ORDER:
        if key not in parameters:
            continue
        node = _render_surfprobe_field(key, parameters[key])
        if node is not None:
            surfprobe.append(node)

    for key, value in parameters.items():
        if key in known or key in _SURFPROBE_ROOT_META:
            continue
        surfprobe.append(_tag(key.upper(), value))

    nodes.append({"name": "SURFPROBE", "value": surfprobe})
    return nodes


def _render_surfprobe_field(key: str, value: Any) -> DetchemNode | None:
    if key == "T":
        return {"name": "T/K", "value": value}
    if key == "p":
        return {"name": "p/Pa", "value": value}
    if key == "molefracs":
        return {
            "name": "GASPHASE",
            "value": [_species_block("MOLEFRAC", value)],
        }
    if key == "massfracs":
        return {
            "name": "GASPHASE",
            "value": [_species_block("MASSFRAC", value)],
        }
    if key == "surface":
        if not isinstance(value, Mapping):
            return None
        initial = value.get("initial")
        if not isinstance(initial, Mapping) or not initial:
            return None
        return {
            "name": "SURFACE",
            "value": [_species_block("INITIAL", initial)],
        }
    return _tag(key.upper(), value)


def _tag(name: str, data: Any) -> DetchemNode:
    if isinstance(data, Mapping):
        children: list[DetchemNode] = []
        for key, value in data.items():
            if key == "molefracs":
                children.append(_species_block("MOLEFRAC", value))
            elif key == "massfracs":
                children.append(_species_block("MASSFRAC", value))
            elif isinstance(value, (Mapping, list)):
                children.append(_tag(key.upper(), value))
            else:
                children.append({"name": key, "value": value})
        return {"name": name, "value": children}

    if isinstance(data, Sequence) and not isinstance(data, (str, bytes)):
        return {
            "name": name,
            "value": [
                {
                    "value": (
                        " ".join(str(x) for x in row)
                        if isinstance(row, Sequence) and not isinstance(row, (str, bytes))
                        else str(row)
                    )
                }
                for row in data
            ],
        }

    return {"name": name, "value": data}


def _species_block(tag_name: str, composition: Mapping[str, Any]) -> DetchemNode:
    return {
        "name": tag_name,
        "value": [
            {"value": f"{species} {amount}"} for species, amount in composition.items()
        ],
    }
