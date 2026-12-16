"""Map CstrParameters-shaped dicts to DetchemNode trees for cstr.inp."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from detchem.drivers.shared.render_surface_model import maybe_render_surface_model
from detchem.lib.detchem_node import DetchemNode

# Order matches docs/specs/cstr/EXAMPLE.md / examples/cstr/manual_example.
_CSTR_KEY_ORDER = (
    "INITIAL",
    "INLET",
    "p/Pa",
    "time",
    "volume",
    "surface",
    "isothermal",
    "dT/s",
    "dT/min",
    "cov_relax",
    "ini_surf",
    "thermal_coverage_contribution",
    "fileNr",
    "dt_out",
    "atol",
    "rtol",
    "h",
    "CASCADE",
)

_CSTR_ROOT_META = frozenset({"surface_model"})

_INITIAL_KEY_ORDER = ("T", "MOLEFRAC", "MASSFRAC", "COVERAGE")
_INLET_KEY_ORDER = ("T", "MOLEFRAC", "MASSFRAC", "Vflux")
_CASCADE_KEY_ORDER = ("nsect", "aspect", "reset_coverage")

_SPECIES_BLOCKS = frozenset({"MOLEFRAC", "MASSFRAC", "COVERAGE"})

# Fixed ``fileNr=1`` so CstrOutput can load ``cstr001.plt``.
_FIXED_OUTPUT_FILENR = 1

def ensure_default_cstr_params(parameters: Mapping[str, Any]) -> dict[str, Any]:
    """Return parameters with ``fileNr`` forced to 1 for output loaders."""
    params = dict(parameters)
    params["fileNr"] = _FIXED_OUTPUT_FILENR
    return params


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build optional ``<SURFACE-MODEL>`` + ``<CSTR>`` from a parameters dict."""
    nodes: list[DetchemNode] = []
    surface_node = maybe_render_surface_model(parameters)
    if surface_node is not None:
        nodes.append(surface_node)

    children: list[DetchemNode] = []
    known = set(_CSTR_KEY_ORDER)

    for key in _CSTR_KEY_ORDER:
        if key not in parameters:
            continue
        children.append(_render_field(key, parameters[key]))

    for key, value in parameters.items():
        if key in known or key in _CSTR_ROOT_META:
            continue
        children.append(_render_unknown(key, value))

    nodes.append({"name": "CSTR", "value": children})
    return nodes


def _render_field(key: str, value: Any) -> DetchemNode:
    if key == "INITIAL":
        return _ordered_block("INITIAL", value, _INITIAL_KEY_ORDER)
    if key == "INLET":
        return _ordered_block("INLET", value, _INLET_KEY_ORDER)
    if key == "CASCADE":
        return _ordered_block("CASCADE", value, _CASCADE_KEY_ORDER)
    return {"name": key, "value": value}


def _ordered_block(
    tag_name: str, data: Mapping[str, Any], key_order: tuple[str, ...]
) -> DetchemNode:
    known = set(key_order)
    children: list[DetchemNode] = []
    for key in key_order:
        if key not in data:
            continue
        children.append(_render_nested_field(key, data[key]))
    for key, value in data.items():
        if key in known:
            continue
        children.append(_render_nested_field(key, value))
    return {"name": tag_name, "value": children}


def _render_nested_field(key: str, value: Any) -> DetchemNode:
    if key in _SPECIES_BLOCKS and isinstance(value, Mapping):
        return _species_block(key, value)
    return {"name": key, "value": value}


def _species_block(tag_name: str, composition: Mapping[str, Any]) -> DetchemNode:
    return {
        "name": tag_name,
        "value": [{"value": f"{species} {amount}"} for species, amount in composition.items()],
    }


def _render_unknown(key: str, value: Any) -> DetchemNode:
    if isinstance(value, Mapping):
        return {
            "name": key.upper(),
            "value": [{"name": k, "value": v} for k, v in value.items()],
        }
    return {"name": key, "value": value}
