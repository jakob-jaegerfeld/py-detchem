"""Map ChannelParameters-shaped dicts to DetchemNode trees for channel.inp."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from detchem.drivers.shared.render_surface_model import maybe_render_surface_model
from detchem.lib.detchem_node import DetchemNode

_CHANNEL_KEY_ORDER = (
    "basics",
    "sections",
    "solver",
    "tolerance",
    "output",
    "inlet",
    "tprofile",
)

_CHANNEL_ROOT_META = frozenset({"Version", "surface_model"})

# Example-aligned defaults (examples/channel/*/channel.inp).
DEFAULT_CHANNEL_SOLVER: dict[str, Any] = {
    "hini": 1.0e-10,
    "hmax": 0.01,
}
DEFAULT_CHANNEL_OUTPUT: dict[str, Any] = {
    "outg": True,
    "outs": True,
    "outflux": True,
    "summary": True,
    "file": 1,
    "monitor": 1,
    "molefrac": True,
}


def ensure_default_channel_params(parameters: Mapping[str, Any]) -> dict[str, Any]:
    """Return a shallow-copied parameters dict with default SOLVER/OUTPUT when needed.

    When ``solver`` or ``output`` is missing or an empty mapping, insert the
    example-aligned defaults so those tags are rendered in ``channel.inp``.
    Existing non-empty values are left unchanged.
    """
    params = dict(parameters)

    existing_solver = params.get("solver")
    if not (isinstance(existing_solver, Mapping) and len(existing_solver) > 0):
        params["solver"] = deepcopy(DEFAULT_CHANNEL_SOLVER)

    existing_output = params.get("output")
    if not (isinstance(existing_output, Mapping) and len(existing_output) > 0):
        params["output"] = deepcopy(DEFAULT_CHANNEL_OUTPUT)

    return params


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build optional SURFACE-MODEL + CHANNEL from a parameters dict.

    Nested dicts become uppercase tags (``basics`` → ``<BASICS>``, ``wall`` → ``<WALL>``).
    Scalars stay ``name = value``. Lists become bare lines inside a tag (TPROFILE tables).
    """
    nodes: list[DetchemNode] = []
    channel: list[DetchemNode] = []

    surface_node = maybe_render_surface_model(parameters)
    if surface_node is not None:
        nodes.append(surface_node)

    known = set(_CHANNEL_KEY_ORDER)
    for key in _CHANNEL_KEY_ORDER:
        if key not in parameters:
            continue
        value = parameters[key]
        if key == "sections":
            channel.extend(_tag("SECTION", section) for section in value)
        else:
            channel.append(_tag(key.upper(), value))

    for key, value in parameters.items():
        if key in known or key in _CHANNEL_ROOT_META:
            continue
        channel.append(_tag(key.upper(), value))

    channel_name = "CHANNEL"
    version = parameters.get("Version")
    if version is not None:
        channel_name = f"CHANNEL Version={version}"
    nodes.append({"name": channel_name, "value": channel})
    return nodes


def _tag(name: str, data: Any) -> DetchemNode:
    """Wrap ``data`` as ``<name>...</name>`` (dict/list) or leave scalars to the caller."""
    if isinstance(data, Mapping):
        children: list[DetchemNode] = []
        for key, value in data.items():
            if key == "molefracs":
                children.append(_species_block("MOLEFRAC", value))
            elif key == "massfracs":
                children.append(_species_block("MASSFRAC", value))
            elif key == "p_relax":
                children.append({"name": "p relax", "value": value})
            elif key == "eff_model" and isinstance(value, Mapping):
                # Species are bare lines under EFF_MODEL (not a nested SPECIES tag).
                kids: list[DetchemNode] = [
                    {"value": str(s)} for s in value.get("species", [])
                ]
                for k, v in value.items():
                    if k != "species":
                        kids.append({"name": k, "value": v})
                children.append({"name": "EFF_MODEL", "value": kids})
            elif isinstance(value, (Mapping, list)):
                children.append(_tag(key.upper(), value))
            else:
                children.append({"name": key, "value": value})
        return {"name": name, "value": children}

    if isinstance(data, Sequence) and not isinstance(data, (str, bytes)):
        # e.g. LINEAR / DISCRETE / ISOTHERM point lists → bare rows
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
