"""Tests for the parametric extrusion corner bracket."""

import os

import pytest
import trimesh
from build123d import Solid, Compound

from printerparts.extrusion import CornerBracket
from printerparts.schema import ValidationError


def _bracket(**overrides):
    params = {"arm_length": 40.0, "width": 25.0, "thickness": 5.0}
    params.update(overrides)
    return CornerBracket(params)


def _mesh(solid):
    verts, tris = solid.tessellate(0.05)
    return trimesh.Trimesh(vertices=[(v.X, v.Y, v.Z) for v in verts], faces=tris)


def test_build_returns_solid():
    solid = _bracket().build()
    assert isinstance(solid, (Solid, Compound))
    assert solid.volume > 0
    assert solid.is_valid


def test_build_is_watertight():
    solid = _bracket().build()
    mesh = _mesh(solid)
    assert mesh.is_watertight
    assert mesh.volume > 0


def test_defaults_are_applied():
    part = CornerBracket({"arm_length": 40, "width": 25, "thickness": 5})
    assert part.parameters["holes"] == 2
    assert part.parameters["screw_dia"] == 5.2
    # ints widened to floats
    assert part.parameters["arm_length"] == 40.0
    assert isinstance(part.parameters["thickness"], float)


def test_volume_tracks_arm_length():
    small = _bracket(arm_length=20).build().volume
    large = _bracket(arm_length=60).build().volume
    assert large > small


def test_hole_count_changes_volume():
    one = _bracket(holes=1).build().volume
    three = _bracket(holes=3).build().volume
    # more holes remove more material
    assert three < one
    # both remain valid and watertight
    assert three > 0
    assert _mesh(_bracket(holes=3).build()).is_watertight


def test_counterbore_depth_must_be_less_than_thickness():
    with pytest.raises(ValidationError, match="counterbore_depth must be less than thickness"):
        _bracket(thickness=5.0, counterbore_depth=5.0).build()


def test_screw_dia_must_be_less_than_counterbore():
    with pytest.raises(ValidationError, match="screw_dia must be less than counterbore_dia"):
        _bracket(screw_dia=10.0, counterbore_dia=9.0).build()


def test_counterbore_must_fit_within_width():
    with pytest.raises(ValidationError, match="counterbore_dia must be less than width"):
        _bracket(width=8.0, counterbore_dia=9.0).build()


def test_counterbore_must_not_overrun_leg_ends():
    # edge_margin smaller than the counterbore radius lets the recess break
    # through the leg tip.
    with pytest.raises(ValidationError, match="counterbore extends past"):
        _bracket(counterbore_dia=16.0, edge_margin=6.0).build()


def test_round_trip_stl(tmp_path):
    part = _bracket()
    path = part.export_stl(str(tmp_path / "bracket.stl"), orient=False)
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0
    # reload the exported mesh and confirm it is also watertight
    mesh = trimesh.load(path)
    assert mesh.is_watertight
    assert mesh.volume > 0


def test_params_resolve_from_dimension_database():
    from printerparts.dimensions import resolve_parameters

    params = resolve_parameters("voron", "v2", "corner_bracket", schema=CornerBracket.schema)
    # database supplies the required physical dimensions
    for key in ("arm_length", "width", "thickness"):
        assert key in params
    part = CornerBracket(params)
    assert part.build().volume > 0
