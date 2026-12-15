from typing import Literal, NotRequired, TypedDict

import pytest

from detchem.custom_types import UnityFraction
from detchem.lib.validate_type_dict import validate_typed_dict


class Meta(TypedDict):
    description: str
    version: NotRequired[str]


class Section(TypedDict):
    gaschem: bool
    name: NotRequired[str]


class Params(TypedDict):
    x: int
    y: str
    z: NotRequired[float]
    meta: Meta
    sections: list[Section]
    molefracs: UnityFraction
    kind: Literal["a", "b"]


def _valid_params() -> Params:
    return {
        "x": 10,
        "y": "hello",
        "meta": {"description": "demo"},
        "sections": [{"gaschem": True}],
        "molefracs": {"O2": 0.21, "N2": "*"},
        "kind": "a",
    }


def test_valid_typed_dict_passes() -> None:
    data = _valid_params()
    data["z"] = 3.14
    data["meta"] = {"description": "demo", "version": "1"}
    validate_typed_dict(data, Params)


def test_missing_required_key() -> None:
    data = _valid_params()
    del data["x"]
    with pytest.raises(ValueError, match=r"Missing parameter: 'x'"):
        validate_typed_dict(data, Params)


def test_extra_key_rejected() -> None:
    data = _valid_params()
    data["extra"] = 1  # type: ignore[typeddict-unknown-key]
    with pytest.raises(ValueError, match=r"Unexpected parameter: 'extra'"):
        validate_typed_dict(data, Params)


def test_extra_key_allowed_when_flag_set() -> None:
    data = _valid_params()
    data["extra"] = 1  # type: ignore[typeddict-unknown-key]
    validate_typed_dict(data, Params, allow_extra_keys=True)


def test_wrong_leaf_type() -> None:
    data = _valid_params()
    data["x"] = "nope"  # type: ignore[typeddict-item]
    with pytest.raises(TypeError, match=r"Invalid type at 'x': expected int"):
        validate_typed_dict(data, Params)


def test_nested_typed_dict_missing_key() -> None:
    data = _valid_params()
    data["meta"] = {}  # type: ignore[typeddict-item]
    with pytest.raises(ValueError, match=r"Missing parameter: 'meta.description'"):
        validate_typed_dict(data, Params)


def test_nested_extra_key() -> None:
    data = _valid_params()
    data["meta"] = {"description": "demo", "unexpected": "x"}  # type: ignore[typeddict-item]
    with pytest.raises(ValueError, match=r"Unexpected parameter: 'meta.unexpected'"):
        validate_typed_dict(data, Params)


def test_optional_key_may_be_omitted() -> None:
    data = _valid_params()
    assert "z" not in data
    validate_typed_dict(data, Params)


def test_float_accepts_int() -> None:
    data = _valid_params()
    data["z"] = 2
    validate_typed_dict(data, Params)


def test_bool_rejected_as_int() -> None:
    data = _valid_params()
    data["x"] = True  # type: ignore[typeddict-item]
    with pytest.raises(TypeError, match=r"expected int"):
        validate_typed_dict(data, Params)


def test_unity_fraction_literal_star() -> None:
    data = _valid_params()
    data["molefracs"] = {"N2": "*", "O2": 0.2}
    validate_typed_dict(data, Params)


def test_unity_fraction_rejects_bad_value() -> None:
    data = _valid_params()
    data["molefracs"] = {"N2": "balance"}  # type: ignore[dict-item]
    with pytest.raises(TypeError, match=r"molefracs.N2"):
        validate_typed_dict(data, Params)


def test_list_of_typed_dicts() -> None:
    data = _valid_params()
    data["sections"] = [{"gaschem": False}, {"gaschem": True, "name": "s1"}]
    validate_typed_dict(data, Params)


def test_list_item_wrong_type() -> None:
    data = _valid_params()
    data["sections"] = [{"gaschem": "yes"}]  # type: ignore[list-item]
    with pytest.raises(TypeError, match=r"sections\[0\]\.gaschem"):
        validate_typed_dict(data, Params)


def test_literal_rejects_unknown() -> None:
    data = _valid_params()
    data["kind"] = "c"  # type: ignore[typeddict-item]
    with pytest.raises(TypeError, match=r"expected one of"):
        validate_typed_dict(data, Params)


def test_non_dict_for_typed_dict() -> None:
    with pytest.raises(TypeError, match=r"expected Params"):
        validate_typed_dict([1, 2, 3], Params)
