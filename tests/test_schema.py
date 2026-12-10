"""Tests for the parameter-schema validation layer."""

import pytest

from printerparts.schema import ValidationError, validate_parameters


def test_required_missing():
    schema = {"length": {"type": "float", "required": True}}
    with pytest.raises(ValidationError, match="missing required parameter 'length'"):
        validate_parameters({}, schema)


def test_default_applied():
    schema = {"height": {"type": "float", "default": 5.0}}
    result = validate_parameters({}, schema)
    assert result["height"] == 5.0


def test_float_accepts_int_and_coerces():
    schema = {"length": {"type": "float"}}
    result = validate_parameters({"length": 10}, schema)
    assert result["length"] == 10.0
    assert isinstance(result["length"], float)


def test_wrong_type_rejected():
    schema = {"name": {"type": "str"}}
    with pytest.raises(ValidationError, match="must be a string"):
        validate_parameters({"name": 42}, schema)


def test_enum_rejected():
    schema = {"mode": {"type": ["a", "b"]}}
    with pytest.raises(ValidationError, match="not one of"):
        validate_parameters({"mode": "c"}, schema)


def test_bounds():
    schema = {"length": {"type": "float", "min": 1.0, "max": 100.0}}
    with pytest.raises(ValidationError, match="below minimum"):
        validate_parameters({"length": 0.5}, schema)
    with pytest.raises(ValidationError, match="above maximum"):
        validate_parameters({"length": 101.0}, schema)


def test_unknown_params_allowed_by_default():
    schema = {"length": {"type": "float"}}
    result = validate_parameters({"length": 3.0, "bogus": 1}, schema)
    assert result == {"length": 3.0}


def test_unknown_params_rejected_when_strict():
    schema = {"length": {"type": "float"}}
    with pytest.raises(ValidationError, match="unknown parameter"):
        validate_parameters({"length": 3.0, "bogus": 1}, schema, allow_unknown=False)


def test_input_not_mutated():
    schema = {"height": {"type": "float", "default": 5.0}}
    params = {}
    validate_parameters(params, schema)
    assert params == {}
