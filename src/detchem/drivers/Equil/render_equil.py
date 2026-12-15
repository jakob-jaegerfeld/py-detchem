"""Map EquilParameters-shaped dicts to DetchemNode trees for equil.inp."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from detchem.lib.detchem_node import DetchemNode

_EQUIL_KEY_ORDER = (
    "species",
    "condensed",
    "p",
    "V",
    "T",
    "const",
    "molefracs",
    "massfracs",
    "atol",
    "rtol",
    "Ttol",
)


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build a single ``<EQUIL>`` root from a parameters dict."""
    children: list[DetchemNode] = []
    known = set(_EQUIL_KEY_ORDER)

    for key in _EQUIL_KEY_ORDER:
        if key not in parameters:
            continue
        children.append(_render_field(key, parameters[key]))

    for key, value in parameters.items():
        if key in known:
            continue
        children.append(_render_unknown(key, value))

    return [{"name": "EQUIL", "value": children}]


def _render_field(key: str, value: Any) -> DetchemNode:
    if key == "species":
        return {
            "name": "SPECIES",
            "value": [{"value": " ".join(str(s) for s in value)}],
        }

    if key == "condensed":
        return {
            "name": "CONDENSED",
            "value": [
                {"value": f"{row['species']} {row['density']}"} for row in value
            ],
        }

    if key == "T":
        return _render_temperature(value)

    if key == "const":
        tokens = value if isinstance(value, Sequence) and not isinstance(value, (str, bytes)) else [value]
        return {"value": f"const {' '.join(str(t) for t in tokens)}"}

    if key == "molefracs":
        return _species_block("MOLEFRAC", value)

    if key == "massfracs":
        return _species_block("MASSFRAC", value)

    return {"name": key, "value": value}


def _render_temperature(value: Any) -> DetchemNode:
    if isinstance(value, Mapping) and "from" in value:
        body = f"from {value['from']} to {value['to']} step {value['step']}"
        return {"name": "T", "value": [{"value": body}]}

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return {
            "name": "T",
            "value": [{"value": " ".join(str(x) for x in value)}],
        }

    return {"name": "T", "value": value}


def _render_unknown(key: str, value: Any) -> DetchemNode:
    if isinstance(value, Mapping):
        return {
            "name": key.upper(),
            "value": [{"name": k, "value": v} for k, v in value.items()],
        }
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        return {
            "name": key.upper(),
            "value": [{"value": str(item)} for item in value],
        }
    return {"name": key, "value": value}


def _species_block(tag_name: str, composition: Mapping[str, Any]) -> DetchemNode:
    return {
        "name": tag_name,
        "value": [{"value": f"{species} {amount}"} for species, amount in composition.items()],
    }
