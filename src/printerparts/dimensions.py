"""YAML dimension-database loader.

The database is a single YAML document with this shape::

    dimensions:
      <platform>:
        <model>:
          parts:
            <part>:
              <parameter>: <value>      # override of a part generator's schema
          parameters:
            <parameter>: <value>        # model-wide defaults
      defaults:
        <parameter>: <value>            # global fallback values

Loading validates the structure and returns plain, nested dicts that a part
generator can feed straight into ``PrinterPart`` after merging with its schema
defaults.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Union

import yaml

__all__ = [
    "load_dimensions",
    "get_platform_dimensions",
    "get_part_parameters",
    "resolve_parameters",
]


def _require_mapping(data: Any, context: str) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError(f"invalid dimensions database: {context} must be a mapping")
    return data


def load_dimensions(file_path: Union[str, Path] = "") -> Dict[str, Any]:
    """Load the dimensions database from *file_path* (default: bundled file).

    Returns the ``dimensions`` mapping with structural validation applied.
    """
    if file_path == "":
        file_path = str(Path(__file__).parent / "dimensions.yaml")

    with open(str(file_path), "r", encoding="utf-8") as handle:
        document = yaml.safe_load(handle)

    if not isinstance(document, dict) or "dimensions" not in document:
        raise ValueError(
            "invalid dimensions file: expected a top-level 'dimensions' mapping"
        )

    return _require_mapping(document["dimensions"], "dimensions")


def get_platform_dimensions(
    platform: str, model: Optional[str] = None
) -> Dict[str, Any]:
    """Return the ``{model: {...}}`` mapping for *platform*, or a single model."""
    dimensions = load_dimensions()

    if platform not in dimensions:
        raise ValueError(f"platform {platform!r} not found in dimensions database")

    platform_data = _require_mapping(dimensions[platform], f"platform {platform!r}")

    if model is not None:
        if model not in platform_data:
            raise ValueError(f"model {model!r} not found for platform {platform!r}")
        return _require_mapping(platform_data[model], f"model {platform}/{model!r}")

    return platform_data


def get_part_parameters(platform: str, model: str, part: str) -> Dict[str, Any]:
    """Return the parameter-override dict for a single ``platform/model/part``."""
    model_data = get_platform_dimensions(platform, model)

    parts = model_data.get("parts")
    if not isinstance(parts, dict):
        raise ValueError(f"no 'parts' mapping defined for {platform}/{model}")

    if part not in parts:
        raise ValueError(f"part {part!r} not found for {platform}/{model}")

    return _require_mapping(parts[part], f"part {platform}/{model}/{part!r}")


def resolve_parameters(
    platform: str,
    model: str,
    part: str,
    schema: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Resolve a part's parameters by layering defaults -> model -> part.

    Layers (lowest to highest precedence): ``dimensions.defaults``, the model's
    ``parameters`` block, then the part's own overrides.  The result only
    contains keys that appear in *schema* when one is supplied.
    """
    dimensions = load_dimensions()
    merged: Dict[str, Any] = {}

    defaults = dimensions.get("defaults")
    if isinstance(defaults, dict):
        merged.update(defaults)

    if platform in dimensions and isinstance(dimensions[platform], dict):
        model_data = dimensions[platform].get(model, {})
        if isinstance(model_data, dict) and isinstance(model_data.get("parameters"), dict):
            merged.update(model_data["parameters"])

    part_params = get_part_parameters(platform, model, part)
    merged.update(part_params)

    if schema is not None:
        merged = {k: v for k, v in merged.items() if k in schema}

    return merged
