"""Map PBRParameters-shaped dicts to DetchemNode trees for pbr.inp."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from detchem.drivers.shared.render_surface_model import (
    maybe_render_surface_model,
    ordered_mapping,
)
from detchem.lib.detchem_node import DetchemNode

_PBR_KEY_ORDER = (
    "geometry",
    "initial",
    "process",
    "t_profile",
    "solver",
    "output",
)

_GEOMETRY_KEY_ORDER = (
    "reactor",
    "radius",
    "second_dimension",
    "sections",
    "wall",
)

_PBR_ROOT_META = frozenset({"surface_model"})

# Python field → DETCHEM member name (when they differ).
_MEMBER_ALIASES = {
    "Fcat_geo": "Fcat/geo",
    "t_profile": "T-PROFILE",
}


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build optional SURFACE-MODEL + PBR from a parameters dict."""
    nodes: list[DetchemNode] = []
    pbr: list[DetchemNode] = []

    surface_node = maybe_render_surface_model(parameters)
    if surface_node is not None:
        nodes.append(surface_node)

    known = set(_PBR_KEY_ORDER)
    for key in _PBR_KEY_ORDER:
        if key not in parameters:
            continue
        value = parameters[key]
        if key == "geometry":
            pbr.append(
                _tag("GEOMETRY", ordered_mapping(value, _GEOMETRY_KEY_ORDER))
            )
        elif key == "t_profile":
            pbr.append(_tag("T-PROFILE", value))
        else:
            pbr.append(_tag(key.upper(), value))

    for key, value in parameters.items():
        if key in known or key in _PBR_ROOT_META:
            continue
        pbr.append(_tag(key.upper(), value))

    nodes.append({"name": "PBR", "value": pbr})
    return nodes


def _tag(name: str, data: Any) -> DetchemNode:
    if isinstance(data, Mapping):
        children: list[DetchemNode] = []
        for key, value in data.items():
            if key == "molefracs":
                children.append(_species_block("MOLEFRAC", value))
            elif key == "massfracs":
                children.append(_species_block("MASSFRAC", value))
            elif key == "sections":
                children.extend(_tag("SECTION", section) for section in value)
            elif key == "wall":
                children.append(_tag("WALL", value))
            elif key == "coolant":
                children.append(_tag("COOLANT", value))
            elif key == "chemsurf":
                children.append(_tag("CHEMSURF", value))
            elif key in _MEMBER_ALIASES and not isinstance(value, (Mapping, list)):
                children.append({"name": _MEMBER_ALIASES[key], "value": value})
            elif isinstance(value, (Mapping, list)):
                children.append(_tag(key.upper(), value))
            else:
                member = _MEMBER_ALIASES.get(key, key)
                children.append({"name": member, "value": value})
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
        "value": [{"value": f"{species} {amount}"} for species, amount in composition.items()],
    }
