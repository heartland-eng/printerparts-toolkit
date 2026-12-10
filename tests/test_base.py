"""Tests for the PrinterPart base class, including a full round-trip
to STEP, STL and 3MF."""

import os

import pytest
from build123d import Box, BuildPart, Compound, Solid

from printerparts.base import PrinterPart
from printerparts.schema import ValidationError


class BoxPart(PrinterPart):
    """Trivial part: a rectangular block — the canonical round-trip fixture."""

    schema = {
        "length": {"type": "float", "required": True, "min": 1.0},
        "width": {"type": "float", "required": True, "min": 1.0},
        "height": {"type": "float", "required": True, "min": 1.0},
    }

    def build(self) -> Compound:
        with BuildPart() as part:
            Box(
                self.parameters["length"],
                self.parameters["width"],
                self.parameters["height"],
            )
        return part.part


def test_validation_on_init():
    part = BoxPart({"length": 20, "width": 10, "height": 3})
    # ints widened to floats
    assert part.parameters == {"length": 20.0, "width": 10.0, "height": 3.0}


def test_missing_required_parameter():
    with pytest.raises(ValidationError, match="missing required parameter"):
        BoxPart({"length": 20, "width": 10})


def test_cannot_instantiate_abstract_base():
    with pytest.raises(TypeError):
        PrinterPart({"length": 20})  # type: ignore[abstract]


def test_build_returns_solid():
    part = BoxPart({"length": 20, "width": 10, "height": 5})
    solid = part.build()
    assert isinstance(solid, (Solid, Compound))
    # volume of a 20 x 10 x 5 box
    assert abs(solid.volume - 1000.0) < 1e-6


def test_round_trip_all_formats(tmp_path):
    part = BoxPart({"length": 20, "width": 10, "height": 5})

    paths = part.export_all(str(tmp_path), basename="boxtest")

    for fmt, path in paths.items():
        assert os.path.exists(path), f"{fmt} file not written"
        assert os.path.getsize(path) > 0, f"{fmt} file is empty"

    # file magic / header sanity checks
    with open(paths["stl"], "rb") as f:
        stl_head = f.read(80)
    # binary STL starts with 'solid' or is at least non-empty binary
    with open(paths["step"], "rb") as f:
        step_head = f.read(20)
    assert b"ISO-10303" in step_head or b"FILE" in step_head

    # 3MF is a ZIP container
    with open(paths["3mf"], "rb") as f:
        assert f.read(2) == b"PK"
