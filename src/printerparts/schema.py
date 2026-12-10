"""Schema validation for printer-part parameters.

Each ``PrinterPart`` subclass declares a ``schema`` class attribute mapping a
parameter name to a specification dict.  Supported spec keys:

``type``
    ``float``, ``int``, ``str``, ``bool``, or a ``list`` of allowed values.
    ``float`` also accepts ``int`` (widened automatically).
``required`` (default ``False``)
    Raise if the parameter is absent.
``default``
    Applied when the parameter is absent.
``min`` / ``max``
    Numeric bounds (inclusive).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = ["ValidationError", "validate_parameters"]


class ValidationError(ValueError):
    """Raised when a parameter dict does not satisfy a part's schema."""


def _check_type(name: str, value: Any, spec: Dict[str, Any]) -> Any:
    expected = spec.get("type")
    if expected is None:
        return value

    # enum-style: a list/tuple of allowed literal values
    if isinstance(expected, (list, tuple)):
        if value not in expected:
            allowed = ", ".join(repr(v) for v in expected)
            raise ValidationError(
                f"parameter {name!r}={value!r} is not one of [{allowed}]"
            )
        return value

    if expected == "float":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(f"parameter {name!r} must be a number, got {type(value).__name__}")
        return float(value)
    if expected == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError(f"parameter {name!r} must be an integer, got {type(value).__name__}")
        return value
    if expected == "str":
        if not isinstance(value, str):
            raise ValidationError(f"parameter {name!r} must be a string, got {type(value).__name__}")
        return value
    if expected == "bool":
        if not isinstance(value, bool):
            raise ValidationError(f"parameter {name!r} must be a boolean, got {type(value).__name__}")
        return value

    raise ValidationError(f"unknown type {expected!r} in schema for {name!r}")


def validate_parameters(
    parameters: Dict[str, Any],
    schema: Optional[Dict[str, Any]],
    *,
    allow_unknown: bool = True,
) -> Dict[str, Any]:
    """Validate *parameters* against *schema*, returning a normalized copy.

    Defaults are applied, types are checked/coerced, and numeric bounds are
    enforced.  The input dict is not modified.
    """
    if schema is None:
        return dict(parameters)

    normalized: Dict[str, Any] = {}

    for name, spec in schema.items():
        if not isinstance(spec, dict):
            raise ValidationError(f"schema entry for {name!r} must be a dict")

        if name in parameters:
            value = parameters[name]
        elif spec.get("required", False):
            raise ValidationError(f"missing required parameter {name!r}")
        elif "default" in spec:
            value = spec["default"]
        else:
            continue  # optional, no default -> omitted entirely

        value = _check_type(name, value, spec)

        lo = spec.get("min")
        hi = spec.get("max")
        if lo is not None and value < lo:
            raise ValidationError(f"parameter {name!r}={value!r} below minimum {lo!r}")
        if hi is not None and value > hi:
            raise ValidationError(f"parameter {name!r}={value!r} above maximum {hi!r}")

        normalized[name] = value

    if not allow_unknown:
        unknown = set(parameters) - set(schema)
        if unknown:
            raise ValidationError(
                f"unknown parameter(s): {', '.join(sorted(repr(u) for u in unknown))}"
            )

    return normalized
