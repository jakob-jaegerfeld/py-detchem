from detchem.lib.detchem_node import stringify_boolean, stringify_detchem_node


def test_stringify_boolean() -> None:
    assert stringify_boolean(True) == "y"
    assert stringify_boolean(False) == "n"


def test_stringify_scalar_assignment() -> None:
    text = stringify_detchem_node({"name": "ngrid", "value": 15})
    assert text == "ngrid = 15"


def test_stringify_bool_assignment() -> None:
    text = stringify_detchem_node({"name": "surfchem", "value": True})
    assert text == "surfchem = y"


def test_stringify_unnamed_line() -> None:
    text = stringify_detchem_node({"value": "NO2 0.1"}, indent=1)
    assert text == "  NO2 0.1"


def test_stringify_nested_tag() -> None:
    text = stringify_detchem_node(
        {
            "name": "BASICS",
            "value": [
                {"name": "ngrid", "value": 15},
                {"name": "zmax", "value": 0.1},
            ],
        }
    )
    assert "<BASICS>" in text
    assert "</BASICS>" in text
    assert "  ngrid = 15" in text
    assert "  zmax = 0.1" in text

def test_stringify_none_value() -> None:
    text = stringify_detchem_node(
        {
            "name": "optional",
            "value": [None],
        }
    )
    print(text)
    assert text == "optional = None"

if __name__ == "__main__":
    test_stringify_none_value()
    print("All tests passed.")