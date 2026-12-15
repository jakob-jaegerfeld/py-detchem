"""Map BatchParameters-shaped dicts to DetchemNode trees for batch.inp."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from detchem.drivers.shared.render_surface_model import maybe_render_surface_model
from detchem.lib.detchem_node import DetchemNode

# Order matches examples/batch/manual_example_* (rtol before atol).
_BATCH_KEY_ORDER = (
    "solver_id",
    "p/Pa",
    "V/m3",
    "A/m2",
    "time",
    "ini_surf",
    "cov_relax",
    "h",
    "hmax",
    "rtol",
    "atol",
    "daesol_ESW",
    "daesol_ETA",
    "MOLEFRAC",
    "MASSFRAC",
    "COVERAGE",
    "V_PROFILE",
    "P_PROFILE",
    "T_PROFILE",
    "CONST_QUANTITY",
    "OUTPUT",
)

# Rendered outside ``<BATCH>`` (sibling ``<SURFACE-MODEL>``).
_BATCH_ROOT_META = frozenset({"surface_model"})

_CONST_QUANTITY_KEY_ORDER = (
    "T/K",
    "const_quantity",
    "surf_thermdata",
)

_OUTPUT_KEY_ORDER = (
    "mole",
    "concentration",
    "mole_fraction",
    "mass_fraction",
    "fileNr",
    "dt_out",
    "monitor",
)

# All quantity ``.plt`` files on; fixed ``fileNr=1`` (matches BatchOutput loaders).
# ``dt_out`` omitted → DETCHEM writes every integration step.
DEFAULT_BATCH_OUTPUT: dict[str, Any] = {
    "mole": True,
    "concentration": True,
    "mole_fraction": True,
    "mass_fraction": True,
    "fileNr": 1,
}

_FIXED_OUTPUT_FILENR = 1


def ensure_default_batch_output(parameters: Mapping[str, Any]) -> dict[str, Any]:
    """Return parameters with a default ``OUTPUT`` block and fixed ``fileNr``.

    - Missing / empty ``OUTPUT`` → enable all quantity files (no ``dt_out``).
    - Non-empty ``OUTPUT`` → keep user flags (``dt_out``, ``monitor``, …) but
      always force ``fileNr=1`` (not a user-facing parameter).
    """
    params = dict(parameters)
    existing = params.get("OUTPUT")
    if not (isinstance(existing, Mapping) and len(existing) > 0):
        params["OUTPUT"] = deepcopy(DEFAULT_BATCH_OUTPUT)
        return params

    output = dict(existing)
    output["fileNr"] = _FIXED_OUTPUT_FILENR
    params["OUTPUT"] = output
    return params

_SPECIES_BLOCKS = frozenset({"MOLEFRAC", "MASSFRAC", "COVERAGE"})
_PROFILE_BLOCKS = frozenset({"V_PROFILE", "P_PROFILE", "T_PROFILE"})


def parameters_to_application_nodes(parameters: Mapping[str, Any]) -> list[DetchemNode]:
    """Build optional ``<SURFACE-MODEL>`` + ``<BATCH>`` from a parameters dict.

    Skips ``SENSITIVITY`` (manual_only; not exercised by example fixtures).
    """
    nodes: list[DetchemNode] = []
    surface_node = maybe_render_surface_model(parameters)
    if surface_node is not None:
        nodes.append(surface_node)

    children: list[DetchemNode] = []
    known = set(_BATCH_KEY_ORDER)

    for key in _BATCH_KEY_ORDER:
        if key not in parameters:
            continue
        children.append(_render_field(key, parameters[key]))

    for key, value in parameters.items():
        if key in known or key == "SENSITIVITY" or key in _BATCH_ROOT_META:
            continue
        children.append(_render_unknown(key, value))

    nodes.append({"name": "BATCH", "value": children})
    return nodes


def _render_field(key: str, value: Any) -> DetchemNode:
    if key in _SPECIES_BLOCKS:
        return _species_block(key, value)

    if key in _PROFILE_BLOCKS:
        return _profile_block(key, value)

    if key == "CONST_QUANTITY":
        return _ordered_tag("CONST_QUANTITY", value, _CONST_QUANTITY_KEY_ORDER)

    if key == "OUTPUT":
        return _ordered_tag("OUTPUT", value, _OUTPUT_KEY_ORDER)

    return {"name": key, "value": value}


def _ordered_tag(name: str, data: Mapping[str, Any], key_order: tuple[str, ...]) -> DetchemNode:
    known = set(key_order)
    children: list[DetchemNode] = []
    for key in key_order:
        if key not in data:
            continue
        children.append({"name": key, "value": data[key]})
    for key, value in data.items():
        if key in known:
            continue
        children.append({"name": key, "value": value})
    return {"name": name, "value": children}


def _profile_block(tag_name: str, rows: Sequence[Any]) -> DetchemNode:
    return {
        "name": tag_name,
        "value": [
            {
                "value": (
                    " ".join(str(x) for x in row)
                    if isinstance(row, Sequence) and not isinstance(row, (str, bytes))
                    else str(row)
                )
            }
            for row in rows
        ],
    }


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
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        if value and isinstance(value[0], Sequence) and not isinstance(value[0], (str, bytes)):
            return _profile_block(key.upper(), value)
        return {
            "name": key.upper(),
            "value": [{"value": str(item)} for item in value],
        }
    return {"name": key, "value": value}
