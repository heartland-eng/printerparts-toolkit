"""Tests for the parametric T-slot t-nut."""

import os
import struct

import numpy as np
import pytest
from build123d import Solid, Compound

from printerparts.fasteners import TSlotNut
from printerparts.schema import ValidationError


def _nut(**overrides):
    params = {
        "length": 12.0,
        "flange_width": 8.0,
        "flange_thickness": 3.0,
        "stem_width": 6.0,
        "stem_height": 4.0,
    }
    params.update(overrides)
    return TSlotNut(params)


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
    solid = _nut().build()
    assert isinstance(solid, (Solid, Compound))
    assert solid.volume > 0
    assert solid.is_valid


def test_build_is_watertight():
    assert _is_watertight(_nut().build())


def test_build_is_watertight_without_nut_trap():
    assert _is_watertight(_nut(nut_trap=False).build())


def test_defaults_are_applied():
    part = TSlotNut({
        "length": 12, "flange_width": 8, "flange_thickness": 3,
        "stem_width": 6, "stem_height": 4,
    })
    assert part.parameters["screw_dia"] == 3.4
    assert part.parameters["nut_af"] == 5.5
    assert part.parameters["nut_trap"] is True
    # ints widened to floats
    assert part.parameters["length"] == 12.0
    assert isinstance(part.parameters["flange_thickness"], float)


def test_volume_tracks_length():
    small = _nut(length=8).build().volume
    large = _nut(length=24).build().volume
    assert large > small


def test_nut_trap_removes_material():
    with_trap = _nut(nut_trap=True).build().volume
    without_trap = _nut(nut_trap=False).build().volume
    assert with_trap < without_trap
    assert with_trap > 0


def test_stem_must_not_exceed_flange():
    with pytest.raises(ValidationError, match="stem_width must not exceed flange_width"):
        _nut(stem_width=10.0, flange_width=8.0).build()


def test_screw_must_fit_within_stem():
    with pytest.raises(ValidationError, match="screw_dia must be less than stem_width"):
        _nut(screw_dia=7.0, stem_width=6.0).build()


def test_screw_must_be_smaller_than_nut():
    with pytest.raises(ValidationError, match="screw_dia must be less than nut_af"):
        _nut(screw_dia=5.0, nut_af=4.5).build()


def test_nut_depth_must_be_less_than_flange_thickness():
    with pytest.raises(ValidationError, match="nut_depth must be less than flange_thickness"):
        _nut(flange_thickness=2.0, nut_depth=2.0).build()


def test_nut_pocket_must_fit_within_flange_width():
    with pytest.raises(ValidationError, match="too large for flange_width"):
        _nut(flange_width=6.0, nut_af=6.0).build()


def test_nut_pocket_must_fit_within_length():
    with pytest.raises(ValidationError, match="must not exceed length"):
        _nut(length=5.0, nut_af=5.5).build()


def test_round_trip_stl(tmp_path):
    part = _nut()
    path = part.export_stl(str(tmp_path / "nut.stl"), orient=False)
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

    params = resolve_parameters("voron", "v2", "t_slot_nut", schema=TSlotNut.schema)
    # database supplies the required physical dimensions
    for key in ("length", "flange_width", "flange_thickness", "stem_width", "stem_height"):
        assert key in params
    part = TSlotNut(params)
    assert part.build().volume > 0
    assert _is_watertight(part.build())
