"""Tests for the print-optimized orientation pipeline."""

import math

from build123d import Axis, Box, BuildPart

from printerparts.orientation import largest_planar_normal, orient_for_print


def _tilted_box():
    with BuildPart() as p:
        Box(20, 10, 5)
    return p.part.rotate(Axis((0, 0, 0), (1, 0, 0)), 30)


def test_orients_flat_face_down():
    solid = _tilted_box()
    oriented = orient_for_print(solid)

    normal, _area = largest_planar_normal(oriented)
    assert normal.Z < -0.99, "largest face is not pointing down"


def test_sits_on_build_plate():
    solid = _tilted_box()
    oriented = orient_for_print(solid)
    assert abs(oriented.bounding_box().min.Z) < 1e-6


def test_does_not_mutate_input():
    solid = _tilted_box()
    before = solid.bounding_box().min.Z
    orient_for_print(solid)
    assert abs(solid.bounding_box().min.Z - before) < 1e-9


def test_already_flat_part_is_unchanged_orientation():
    with BuildPart() as p:
        Box(20, 10, 5)
    solid = p.part
    oriented = orient_for_print(solid)
    normal, _area = largest_planar_normal(oriented)
    assert normal.Z < -0.99
    assert abs(oriented.bounding_box().min.Z) < 1e-6
