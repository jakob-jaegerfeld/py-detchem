"""Shared DetchemNode rendering for ``<SURFACE-MODEL>`` blocks."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from detchem.lib.detchem_node import DetchemNode

SURFACE_MODEL_KEY_ORDER = (
    "chemsurf",
    "Fcatgeo",
    "mixed_diff",
    "random_pore",
    "molecular_diff",
    "knudsen_diff",
    "eff_model",
)

_DIFFUSION_KEYS = frozenset(
    {"mixed_diff", "random_pore", "molecular_diff", "knudsen_diff"}
)
_YES_NO_KEYS = frozenset({"analytical", "write_file"})

DEFAULT_CHEMSURF: dict[str, Any] = {"time": 1.0}
DEFAULT_SURFACE_MODEL: dict[str, Any] = {
    "chemsurf": dict(DEFAULT_CHEMSURF),
    "Fcatgeo": 1.0,
}


def ordered_mapping(data: Mapping[str, Any], key_order: tuple[str, ...]) -> dict[str, Any]:
    """Return a dict with known keys first (in ``key_order``), then any extras."""
    known = set(key_order)
    ordered = {key: data[key] for key in key_order if key in data}
    for key, value in data.items():
        if key not in known:
            ordered[key] = value
    return ordered


def ensure_default_surface_model(
    parameters: Mapping[str, Any],
    *,
    inject: bool,
) -> dict[str, Any]:
    """Return a shallow-copied parameters dict with default SURFACE-MODEL when needed.

    When ``inject`` is True:

    - missing / empty ``surface_model`` → insert the full default CHEMSURF /
      Fcatgeo block from the DETCHEM manual;
    - partial ``surface_model`` → fill only missing default keys (e.g. omit
      ``chemsurf`` but set ``Fcatgeo`` → default ``<CHEMSURF>`` is still added).

    Explicit keys already present are never overwritten.
    """
    params = dict(parameters)
    if not inject:
        return params

    existing = params.get("surface_model")
    if not isinstance(existing, Mapping) or len(existing) == 0:
        params["surface_model"] = deepcopy(DEFAULT_SURFACE_MODEL)
        return params

    merged = dict(existing)
    changed = False
    for key, default_value in DEFAULT_SURFACE_MODEL.items():
        if key not in merged:
            merged[key] = deepcopy(default_value)
            changed = True
    if changed:
        params["surface_model"] = merged
    return params


def render_surface_model_node(surface_model: Mapping[str, Any]) -> DetchemNode:
    """Build a ``<SURFACE-MODEL>`` DetchemNode from a parameters mapping."""
    return _tag(
        "SURFACE-MODEL",
        ordered_mapping(surface_model, SURFACE_MODEL_KEY_ORDER),
    )


def maybe_render_surface_model(
    parameters: Mapping[str, Any],
) -> DetchemNode | None:
    """Return a SURFACE-MODEL node when ``parameters`` contains ``surface_model``."""
    if "surface_model" not in parameters:
        return None
    return render_surface_model_node(parameters["surface_model"])


def _yes_no(value: Any) -> Any:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return value


def _normalize_chemsurf(data: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: (_yes_no(value) if key in _YES_NO_KEYS else value)
        for key, value in data.items()
    }


def _tag(name: str, data: Any) -> DetchemNode:
    if isinstance(data, Mapping):
        children: list[DetchemNode] = []
        for key, value in data.items():
            if key == "eff_model" and isinstance(value, Mapping):
                kids: list[DetchemNode] = [
                    {"value": str(s)} for s in value.get("species", [])
                ]
                for k, v in value.items():
                    if k != "species":
                        kids.append({"name": k, "value": v})
                children.append({"name": "EFF_MODEL", "value": kids})
            elif key == "chemsurf" and isinstance(value, Mapping):
                children.append(_tag("CHEMSURF", _normalize_chemsurf(value)))
            elif key in _DIFFUSION_KEYS:
                children.append(_tag(key.upper(), value))
            elif isinstance(value, (Mapping, list)):
                children.append(_tag(key.upper(), value))
            else:
                member_value = _yes_no(value) if key in _YES_NO_KEYS else value
                children.append({"name": key, "value": member_value})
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
