"""Export pipeline: STEP, STL and 3MF output.

STEP and STL are written through build123d's own exporters.  3MF is assembled
via the bundled ``lib3mf`` SDK from a tessellated mesh so the file carries a
proper model + build item (not just raw geometry).

Each exporter applies :func:`printerparts.orientation.orient_for_print` first,
so a part is auto-oriented flat-face-down on the build plate before it is
written.  The input shape is never mutated.
"""

from __future__ import annotations

import os
from typing import Optional

from build123d import Shape, export_step as _bd_export_step, export_stl as _bd_export_stl

from .orientation import orient_for_print

__all__ = ["export_step", "export_stl", "export_3mf", "export"]

DEFAULT_TOLERANCE = 0.1  # mm, linear tessellation deviation


def _oriented(shape: Shape, orient: bool) -> Shape:
    return orient_for_print(shape) if orient else shape


def export_step(
    shape: Shape,
    path: os.PathLike | str,
    *,
    orient: bool = True,
) -> str:
    """Write *shape* to a STEP file at *path*.  Returns the path."""
    result = _oriented(shape, orient)
    _bd_export_step(result, str(path))
    return str(path)


def export_stl(
    shape: Shape,
    path: os.PathLike | str,
    *,
    orient: bool = True,
    tolerance: float = DEFAULT_TOLERANCE,
    ascii_format: bool = False,
) -> str:
    """Write *shape* to an ASCII/binary STL file at *path*.  Returns the path."""
    result = _oriented(shape, orient)
    _bd_export_stl(
        result,
        str(path),
        tolerance=tolerance,
        ascii_format=ascii_format,
    )
    return str(path)


def _shape_to_3mf_mesh(shape: Shape, tolerance: float):
    """Return ``(positions, triangles)`` as lib3mf-ready objects."""
    import lib3mf

    verts, tris = shape.tessellate(tolerance)

    positions = []
    for v in verts:
        p = lib3mf.Position()
        p.Coordinates = (float(v.X), float(v.Y), float(v.Z))
        positions.append(p)

    triangles = []
    for a, b, c in tris:
        t = lib3mf.Triangle()
        t.Indices = (int(a), int(b), int(c))
        triangles.append(t)

    return positions, triangles


def export_3mf(
    shape: Shape,
    path: os.PathLike | str,
    *,
    orient: bool = True,
    tolerance: float = DEFAULT_TOLERANCE,
    name: Optional[str] = None,
) -> str:
    """Write *shape* to a 3MF file at *path*.  Returns the path."""
    import lib3mf

    result = _oriented(shape, orient)
    positions, triangles = _shape_to_3mf_mesh(result, tolerance)

    wrapper = lib3mf.Wrapper()
    model = wrapper.CreateModel()
    mesh = model.AddMeshObject()
    mesh.SetName(name or os.path.splitext(os.path.basename(str(path)))[0] or "part")
    mesh.SetGeometry(positions, triangles)

    transform = wrapper.GetIdentityTransform()
    model.AddBuildItem(mesh, transform)

    writer = model.QueryWriter("3mf")
    writer.WriteToFile(str(path))
    return str(path)


def export(
    shape: Shape,
    path: os.PathLike | str,
    *,
    orient: bool = True,
    tolerance: float = DEFAULT_TOLERANCE,
) -> str:
    """Dispatch on the file extension and write *shape* to *path*."""
    suffix = os.path.splitext(str(path))[1].lower()
    if suffix == ".step" or suffix == ".stp":
        return export_step(shape, path, orient=orient)
    if suffix == ".stl":
        return export_stl(shape, path, orient=orient, tolerance=tolerance)
    if suffix == ".3mf":
        return export_3mf(shape, path, orient=orient, tolerance=tolerance)
    raise ValueError(f"unsupported export format: {suffix!r} (expected .step/.stl/.3mf)")
