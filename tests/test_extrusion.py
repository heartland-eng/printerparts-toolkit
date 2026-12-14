"""Tests for the parametric extrusion corner bracket."""

import os
import struct

import numpy as np
import pytest
from build123d import Solid, Compound

from printerparts.extrusion import CornerBracket
from printerparts.schema import ValidationError


def _bracket(**overrides):
    params = {"arm_length": 40.0, "width": 25.0, "thickness": 5.0}
    params.update(overrides)
    return CornerBracket(params)


def _is_watertight(solid, tolerance=0.05):
    """True if every triangle edge has exactly two incident faces.

    This is the standard manifold/closed-mesh test.  build123d's
    :meth:`Shape.tessellate` emits per-face triangles with duplicated boundary
    vertices, so vertices are first welded by rounding onto a fine grid; the
    result matches trimesh's ``is_watertight`` on the same tessellation.
    """
    verts, tris = solid.tessellate(tolerance)
    pts = np.array([(v.X, v.Y, v.Z) for v in verts], dtype=np.float64)
    unique, inverse = np.unique(np.round(pts, 6), axis=0, return_inverse=True)

    faces = np.asarray(tris, dtype=np.int64)
    remapped = inverse[faces]
    n = unique.shape[0]

    edges = np.concatenate(
        [remapped[:, [0, 1]], remapped[:, [1, 2]], remapped[:, [2, 0]]]
    )
    edges = np.sort(edges, axis=1)                    # orient each edge
    key = edges[:, 0] * n + edges[:, 1]               # pack (i, j) -> one int
    _, counts = np.unique(key, return_counts=True)
    return bool((counts == 2).all())


def test_build_returns_solid():
    solid = _bracket().build()
    assert isinstance(solid, (Solid, Compound))
    assert solid.volume > 0
    assert solid.is_valid


def test_build_is_watertight():
    assert _is_watertight(_bracket().build())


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
    assert _is_watertight(_bracket(holes=3).build())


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

    # binary STL: 80-byte header, then a little-endian uint32 triangle count.
    with open(path, "rb") as f:
        header = f.read(80)
        (tri_count,) = struct.unpack("<I", f.read(4))
    assert header[:5] != b"solid" or tri_count > 0  # not an empty ASCII trick
    assert tri_count > 0


def test_params_resolve_from_dimension_database():
    from printerparts.dimensions import resolve_parameters

    params = resolve_parameters("voron", "v2", "corner_bracket", schema=CornerBracket.schema)
    # database supplies the required physical dimensions
    for key in ("arm_length", "width", "thickness"):
        assert key in params
    part = CornerBracket(params)
    assert part.build().volume > 0
