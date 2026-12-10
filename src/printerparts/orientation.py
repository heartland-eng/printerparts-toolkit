"""Print-optimized orientation for build123d solids.

The core heuristic: find the largest planar face of a part, rotate the part so
that face points straight down (-Z, toward the build plate), then translate the
part so its lowest point sits on Z=0.  A part resting on its widest flat face
needs the least support material and the best bed adhesion.

Note: build123d's ``Shape.rotate``/``Shape.translate`` (default ``transform=False``)
return *new* objects rather than mutating in place, so this module builds up a
transformed copy functionally and never touches the input shape.
"""

from __future__ import annotations

import math
from typing import Tuple

from build123d import Axis, GeomType, Shape, Vector

__all__ = ["orient_for_print", "largest_planar_normal"]


def largest_planar_normal(shape: Shape) -> Tuple[Vector, float]:
    """Return ``(normal, area)`` of the largest planar face.

    Falls back to the -Z axis (no rotation) when the shape has no planar face,
    e.g. a pure sphere or torus.
    """
    best_normal = Vector(0, 0, -1)
    best_area = -1.0
    for face in shape.faces():
        if face.geom_type != GeomType.PLANE:
            continue
        if face.area > best_area:
            best_area = face.area
            best_normal = face.normal_at().normalized()
    return best_normal, max(best_area, 0.0)


def _rotation_axis_angle(src: Vector, dst: Vector) -> Tuple[Vector, float]:
    """Return the ``(axis, angle)`` that rotates unit vector *src* onto *dst*."""
    src = src.normalized()
    dst = dst.normalized()
    dot = max(-1.0, min(1.0, src.dot(dst)))
    cross = src.cross(dst)
    if cross.length < 1e-9:
        if dot < 0:
            # anti-parallel: pick any perpendicular axis and rotate 180 degrees
            helper = Vector(0, 0, 1)
            axis = src.cross(helper)
            if axis.length < 1e-9:
                axis = src.cross(Vector(0, 1, 0))
            return axis.normalized(), math.pi
        return Vector(0, 0, 1), 0.0
    return cross.normalized(), math.acos(dot)


def orient_for_print(
    shape: Shape,
    *,
    translate_to_plate: bool = True,
) -> Shape:
    """Return a *new* copy of *shape* reoriented for printing.

    The largest flat face is rotated to point down; the copy is then lowered
    until its lowest point touches Z=0.  The input is never mutated.
    """
    result = shape

    normal, _area = largest_planar_normal(result)
    axis_dir, angle = _rotation_axis_angle(normal, Vector(0, 0, -1))

    if angle > 1e-9:
        # build123d's rotate() takes an angle in degrees.
        result = result.rotate(Axis(Vector(0, 0, 0), axis_dir), math.degrees(angle))

    if translate_to_plate:
        zmin = result.bounding_box().min.Z
        if abs(zmin) > 1e-9:
            result = result.translate((0, 0, -zmin))

    return result
