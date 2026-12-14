"""Corner bracket — a parametric right-angle bracket for joining extruded
aluminium profiles (2020/3030/4040 and friends) on 3D printers.

The bracket is an equal-leg ``L`` with screw slots on each leg so it can be
slid along the extrusion before tightening.  Every mounting hole is a socket-
head clearance hole that is counterbored from the *outer* face, so the screw
head sits flush (or below) the bracket while the shank passes through to a
t-nut in the extrusion slot.

All dimensions are millimetres and declared as named, bounded parameters.
"""

from __future__ import annotations

from typing import Any, Dict, List

from build123d import (
    Align,
    BuildLine,
    BuildPart,
    BuildSketch,
    Cylinder,
    Polyline,
    Pos,
    Rot,
    Shape,
    Solid,
    extrude,
    make_face,
)

from .base import PrinterPart
from .schema import ValidationError

__all__ = ["CornerBracket"]


class CornerBracket(PrinterPart):
    """A parametric V-slot / T-slot extrusion corner (L) bracket.

    Parameters (all millimetres unless noted):

    ``arm_length`` (float, required)
        Length of each leg, measured from the inside corner to the tip.
    ``width`` (float, required)
        Depth of the bracket along the extrusion (the flat face that sits
        against the extrusion's side).
    ``thickness`` (float, required)
        Wall thickness of each leg (the sheet thickness of the ``L``).
    ``holes`` (int, default 2)
        Number of screw slots per leg.
    ``screw_dia`` (float, default 5.2)
        Clearance-hole diameter for the mounting screw (5.2 mm passes an M5).
    ``counterbore_dia`` (float, default 9.0)
        Socket-head-cap-screw head recess diameter (9.0 mm clears an M5 SHCS).
    ``counterbore_depth`` (float, default 2.5)
        Depth of the head recess from the outer face.
    ``edge_margin`` (float, default 10.0)
        Inset of the outermost slot centre from each end of the leg.

    The part is watertight and oriented flat-face-down on export, so it prints
    directly without supports for typical parameter sets.

    Example::

        from printerparts.extrusion import CornerBracket

        bracket = CornerBracket({"arm_length": 40, "width": 25, "thickness": 5})
        bracket.export_all("out/", basename="corner_bracket")
    """

    schema: Dict[str, Any] = {
        "arm_length": {"type": "float", "required": True, "min": 15.0},
        "width": {"type": "float", "required": True, "min": 8.0},
        "thickness": {"type": "float", "required": True, "min": 2.0},
        "holes": {"type": "int", "default": 2, "min": 1, "max": 8},
        "screw_dia": {"type": "float", "default": 5.2, "min": 1.0},
        "counterbore_dia": {"type": "float", "default": 9.0, "min": 2.0},
        "counterbore_depth": {"type": "float", "default": 2.5, "min": 0.5},
        "edge_margin": {"type": "float", "default": 10.0, "min": 2.0},
    }

    def _validate_geometry(self) -> None:
        """Reject parameter combinations that would produce a broken bracket."""
        p = self.parameters
        cb_r = p["counterbore_dia"] / 2.0

        # The counterbore is a blind axial recess; it must not punch through
        # the wall it is cut into.
        if p["counterbore_depth"] >= p["thickness"]:
            raise ValidationError(
                "counterbore_depth must be less than thickness "
                f"(got counterbore_depth={p['counterbore_depth']}, thickness={p['thickness']})"
            )
        # The recess must be larger than the screw it seats.
        if p["screw_dia"] >= p["counterbore_dia"]:
            raise ValidationError(
                "screw_dia must be less than counterbore_dia "
                f"(got screw_dia={p['screw_dia']}, counterbore_dia={p['counterbore_dia']})"
            )
        # The recess must fit within the leg width (and therefore the leg).
        if p["counterbore_dia"] >= p["width"]:
            raise ValidationError(
                "counterbore_dia must be less than width "
                f"(got counterbore_dia={p['counterbore_dia']}, width={p['width']})"
            )

        # Every counterbore must sit fully inside the leg: its centre has to
        # clear the leg ends by at least one counterbore radius.
        centres = self._slot_centres(
            p["arm_length"], p["edge_margin"], p["holes"]
        )
        if centres[0] < cb_r:
            raise ValidationError(
                "the innermost counterbore extends past the inner corner: "
                "increase edge_margin or reduce counterbore_dia "
                f"(got edge_margin={p['edge_margin']}, counterbore_dia={p['counterbore_dia']})"
            )
        if centres[-1] > p["arm_length"] - cb_r:
            raise ValidationError(
                "the outermost counterbore extends past the leg tip: "
                "increase edge_margin or reduce counterbore_dia "
                f"(got edge_margin={p['edge_margin']}, counterbore_dia={p['counterbore_dia']})"
            )

    @staticmethod
    def _slot_centres(arm_length: float, edge_margin: float, holes: int) -> List[float]:
        """Return the ``holes`` slot centres spaced evenly along one leg."""
        if holes == 1:
            return [arm_length / 2.0]
        start, end = edge_margin, arm_length - edge_margin
        step = (end - start) / (holes - 1)
        return [start + i * step for i in range(holes)]

    def build(self) -> Shape:
        self._validate_geometry()

        p = self.parameters
        arm = p["arm_length"]
        t = p["thickness"]
        w = p["width"]
        screw_r = p["screw_dia"] / 2.0
        cb_r = p["counterbore_dia"] / 2.0
        cb_depth = p["counterbore_depth"]
        centres = self._slot_centres(arm, p["edge_margin"], p["holes"])

        # L cross-section (outer boundary of both legs, sharing the corner).
        outline = [
            (0.0, 0.0),
            (arm, 0.0),
            (arm, t),
            (t, t),
            (t, arm),
            (0.0, arm),
        ]

        with BuildPart() as part:
            with BuildSketch():
                with BuildLine():
                    Polyline(*outline, close=True)
                make_face()
            extrude(amount=w)
        solid: Solid = part.part  # type: ignore[assignment]

        cutters: List[Shape] = []
        for c in centres:
            # Right leg: holes on axis Y, counterbored from the y=0 (outer) face.
            cutters.append(self._drill(screw_r, cb_r, cb_depth, t, axis="y", pos=(c, t / 2.0, w / 2.0)))
            # Top leg: holes on axis X, counterbored from the x=0 (outer) face.
            cutters.append(self._drill(screw_r, cb_r, cb_depth, t, axis="x", pos=(t / 2.0, c, w / 2.0)))

        for cutter in cutters:
            solid = solid - cutter

        return solid

    @staticmethod
    def _drill(
        screw_r: float,
        cb_r: float,
        cb_depth: float,
        thickness: float,
        *,
        axis: str,
        pos: tuple,
    ) -> Shape:
        """Return a subtractable cutter: a counterbored through-hole.

        The cutter is a counterbore cylinder (head recess) stacked on a
        clearance cylinder (through-hole).  Both are centred on *axis*; the
        counterbore is positioned so it opens on one outer face and the
        clearance runs through the remaining wall thickness.
        """
        if axis == "y":
            rotate = Rot(90, 0, 0)
        elif axis == "x":
            rotate = Rot(0, -90, 0)
        else:
            raise ValueError(f"axis must be 'x' or 'y', got {axis!r}")

        clearance = Cylinder(radius=screw_r, height=thickness, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        clearance = Pos(*pos) * rotate * clearance

        x, y, z = pos
        if axis == "y":
            cb_centre = (x, cb_depth / 2.0, z)
        else:
            cb_centre = (cb_depth / 2.0, y, z)
        counterbore = Cylinder(radius=cb_r, height=cb_depth, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        counterbore = Pos(*cb_centre) * rotate * counterbore

        return clearance + counterbore
