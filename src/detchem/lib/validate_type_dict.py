"""Runtime validation for TypedDict-shaped parameter trees."""

from __future__ import annotations

import types
from typing import (
    Any,
    Literal,
    NotRequired,
    Required,
    TypeAliasType,
    Union,
    get_args,
    get_origin,
    get_type_hints,
    is_typeddict,
)


def validate_typed_dict(
    data: object,
    expected_type: Any,
    *,
    allow_extra_keys: bool = False,
    _path: str = "",
) -> None:
    """Validate ``data`` against a TypedDict (or nested annotation).

    Raises:
        ValueError: missing required keys or unexpected extra keys.
        TypeError: wrong runtime type for a field value.
    """
    expected_type = _unwrap(expected_type)
    path = _path or "<root>"

    if expected_type is Any:
        return

    if is_typeddict(expected_type):
        if not isinstance(data, dict):
            name = getattr(expected_type, "__name__", "TypedDict")
            raise TypeError(
                f"Invalid type at '{path}': expected {name}, got {type(data).__name__}"
            )

        required = expected_type.__required_keys__
        allowed = required | expected_type.__optional_keys__
        hints = get_type_hints(expected_type)

        for key in required:
            if key not in data:
                child = f"{_path}.{key}" if _path else key
                raise ValueError(f"Missing parameter: '{child}'")

        if not allow_extra_keys:
            for key in data:
                if key not in allowed:
                    child = f"{_path}.{key}" if _path else key
                    raise ValueError(f"Unexpected parameter: '{child}'")

        for key, value in data.items():
            if key in hints:
                child = f"{_path}.{key}" if _path else key
                validate_typed_dict(
                    value, hints[key], allow_extra_keys=allow_extra_keys, _path=child
                )
        return

    origin = get_origin(expected_type)

    if origin is Literal:
        allowed_values = get_args(expected_type)
        if data not in allowed_values:
            raise TypeError(
                f"Invalid value at '{path}': expected one of {allowed_values!r}, got {data!r}"
            )
        return

    if origin is Union or isinstance(expected_type, types.UnionType):
        for arg in get_args(expected_type):
            try:
                validate_typed_dict(
                    data, arg, allow_extra_keys=allow_extra_keys, _path=_path
                )
                return
            except (TypeError, ValueError):
                continue
        raise TypeError(
            f"Invalid type at '{path}': value {data!r} does not match any union variant"
        )

    if origin is list:
        if not isinstance(data, list):
            raise TypeError(
                f"Invalid type at '{path}': expected list, got {type(data).__name__}"
            )
        (item_type,) = get_args(expected_type) or (Any,)
        for i, item in enumerate(data):
            child = f"{_path}[{i}]" if _path else f"[{i}]"
            validate_typed_dict(
                item, item_type, allow_extra_keys=allow_extra_keys, _path=child
            )
        return

    if origin is dict:
        if not isinstance(data, dict):
            raise TypeError(
                f"Invalid type at '{path}': expected dict, got {type(data).__name__}"
            )
        args = get_args(expected_type)
        key_type, val_type = args if len(args) == 2 else (Any, Any)
        for key, value in data.items():
            child = f"{_path}.{key}" if _path else str(key)
            validate_typed_dict(
                key, key_type, allow_extra_keys=allow_extra_keys, _path=f"{child}<key>"
            )
            validate_typed_dict(
                value, val_type, allow_extra_keys=allow_extra_keys, _path=child
            )
        return

    if not _is_leaf(data, expected_type):
        expected_name = getattr(expected_type, "__name__", repr(expected_type))
        raise TypeError(
            f"Invalid type at '{path}': expected {expected_name}, got {type(data).__name__}"
        )


def _unwrap(expected_type: Any) -> Any:
    while isinstance(expected_type, TypeAliasType):
        expected_type = expected_type.__value__
    origin = get_origin(expected_type)
    if origin is NotRequired or origin is Required:
        return _unwrap(get_args(expected_type)[0])
    return expected_type


def _is_leaf(value: object, expected_type: Any) -> bool:
    if expected_type is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type is type(None):
        return value is None
    if isinstance(expected_type, type):
        return isinstance(value, expected_type)
    return False
