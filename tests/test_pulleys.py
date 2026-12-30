"""Tests for the parametric bearing-supported idler pulley."""

import os
import struct

import numpy as np
import pytest
from build123d import Compound, Solid

from printerparts.pulleys import IdlerPulley
from printerparts.schema import ValidationError


def _pulley(**overrides):
    params = {
        "outer_dia": 20.0,
        "width": 10.0,
    }
    params.update(overrides)
    return IdlerPulley(params)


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
    solid = _pulley().build()
    assert isinstance(solid, (Solid, Compound))
    assert solid.volume > 0
    assert solid.is_valid


def test_build_is_watertight():
    assert _is_watertight(_pulley().build())


def test_build_is_watertight_without_flanges():
    assert _is_watertight(_pulley(flanged=False).build())


def test_defaults_are_applied():
    part = IdlerPulley({"outer_dia": 20, "width": 10})
    assert part.parameters["bearing_od"] == 16.0
    assert part.parameters["bearing_id"] == 5.0
    assert part.parameters["bearing_width"] == 5.0
    assert part.parameters["flanged"] is True
    assert part.parameters["flange_dia"] == 26.0
    # ints widened to floats
    assert part.parameters["outer_dia"] == 20.0
    assert isinstance(part.parameters["width"], float)


def test_volume_tracks_outer_diameter():
    small = _pulley(outer_dia=18.0).build().volume
    large = _pulley(outer_dia=24.0).build().volume
    assert large > small


def test_bearing_pocket_removes_material():
    big = _pulley(bearing_od=10.0, bearing_id=4.0).build()
    small = _pulley(bearing_od=16.0, bearing_id=8.0).build()
    # larger bearing pocket + bore removes more material, all else equal
    assert small.volume < big.volume
    assert small.volume > 0


def test_bearing_od_must_be_less_than_outer_dia():
    with pytest.raises(ValidationError, match="bearing_od must be less than outer_dia"):
        _pulley(outer_dia=14.0, bearing_od=16.0).build()


def test_wall_too_thin_is_rejected():
    with pytest.raises(ValidationError, match="wall too thin"):
        _pulley(outer_dia=17.0, bearing_od=16.0).build()


def test_bearing_id_must_be_less_than_bearing_od():
    with pytest.raises(ValidationError, match="bearing_id must be less than bearing_od"):
        _pulley(bearing_od=10.0, bearing_id=12.0).build()


def test_flange_dia_must_exceed_outer_dia():
    with pytest.raises(ValidationError, match="flange_dia must be greater than outer_dia"):
        _pulley(outer_dia=20.0, flange_dia=18.0).build()


def test_pocket_must_leave_retaining_lip():
    with pytest.raises(ValidationError, match="retaining lip remains"):
        _pulley(width=7.0, bearing_width=6.0, flange_thickness=1.5).build()


def test_round_trip_stl(tmp_path):
    part = _pulley()
    path = part.export_stl(str(tmp_path / "pulley.stl"), orient=False)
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

    params = resolve_parameters("voron", "v2", "idler_pulley", schema=IdlerPulley.schema)
    # database supplies the required physical dimensions
    for key in ("outer_dia", "width"):
        assert key in params
    part = IdlerPulley(params)
    assert part.build().volume > 0
    assert _is_watertight(part.build())
