"""Tests for the YAML dimension-database loader."""

import pytest

from printerparts.dimensions import (
    get_part_parameters,
    get_platform_dimensions,
    load_dimensions,
    resolve_parameters,
)


def test_load_bundled_database():
    dimensions = load_dimensions()
    assert "voron" in dimensions
    assert "prusa" in dimensions
    assert "defaults" in dimensions


def test_get_platform_dimensions():
    voron = get_platform_dimensions("voron")
    assert "v0" in voron and "v2" in voron

    v2 = get_platform_dimensions("voron", "v2")
    assert "parts" in v2


def test_get_part_parameters():
    params = get_part_parameters("voron", "v0", "bed_frame")
    assert params["width"] == 120
    assert params["depth"] == 120
    assert params["height"] == 20


def test_unknown_platform_raises():
    with pytest.raises(ValueError, match="not found"):
        get_platform_dimensions("nope")


def test_unknown_model_raises():
    with pytest.raises(ValueError, match="not found"):
        get_platform_dimensions("voron", "v99")


def test_unknown_part_raises():
    with pytest.raises(ValueError, match="not found"):
        get_part_parameters("voron", "v0", "does_not_exist")


def test_resolve_parameters_layering():
    # part override wins over model-wide parameters and defaults
    resolved = resolve_parameters("voron", "v2", "bed_frame")
    assert resolved["width"] == 300
    # model-wide parameter inherited
    assert resolved["wall_thickness"] == 2.0
    # global default inherited
    assert resolved["tolerance"] == 0.1


def test_invalid_yaml_raises(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("totally:\n  - not\n  - a\n  - dimensions\n  - map\n")
    with pytest.raises(ValueError, match="dimensions"):
        load_dimensions(str(bad))
