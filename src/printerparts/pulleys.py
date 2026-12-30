"""Idler pulley — a parametric, bearing-supported idler for 3D-printer belts.

An idler pulley is a toothed-or-smooth wheel that guides a GT2 / 6 mm belt and
spins on a ball bearing pressed into a pocket on one face.  The pulley body is a
single revolved profile (so it is manifold by construction), with a circular
through-bore for the shaft and a bearing pocket recessed from the bottom face.

All dimensions are millimetres and declared as named, bounded parameters.

The part prints flat (bearing pocket face-down to the build plate) without
supports for typical parameter sets.
"""

from __future__ import annotations

from typing import Any, Dict

from build123d import (
    Align,
    Axis,
    BuildLine,
    BuildSketch,
    Cylinder,
    Plane,
    Polyline,
    Shape,
    Solid,
    make_face,
    revolve,
)

from .base import PrinterPart
from .schema import ValidationError

__all__ = ["IdlerPulley"]


class IdlerPulley(PrinterPart):
    """A parametric, bearing-supported belt idler pulley.

    Parameters (all millimetres unless noted):

    ``outer_dia`` (float, required)
        Outer diameter of the pulley body (the running surface the belt rides
        on).
    ``width`` (float, required)
        Total pulley height measured along the axis (including any flanges).
    ``bearing_od`` (float, default 16.0)
        Outer diameter of the bearing pocket (16 mm is a 625ZZ).
    ``bearing_id`` (float, default 5.0)
        Diameter of the through-bore (5 mm is a 625ZZ shaft bore).  The bore
        passes all the way through so the shaft can span the full width.
    ``bearing_width`` (float, default 5.0)
        Depth of the bearing pocket (5 mm is a 625ZZ width).  The pocket is a
        blind recess opening on the bottom face, leaving a retaining lip at the
        top.
    ``flanged`` (bool, default True)
        When True, add a retaining flange at each end to keep the belt from
        walking off the pulley.
    ``flange_dia`` (float, default 26.0)
        Outer diameter of the retaining flanges (larger than ``outer_dia``).
    ``flange_thickness`` (float, default 1.5)
        Axial thickness of each retaining flange.

    The part is watertight and oriented flat-face-down on export.

    Example::

        from printerparts.pulleys import IdlerPulley

        pulley = IdlerPulley({"outer_dia": 20, "width": 10})
        pulley.export_all("out/", basename="idler_pulley")
    """

    schema: Dict[str, Any] = {
        "outer_dia": {"type": "float", "required": True, "min": 8.0},
        "width": {"type": "float", "required": True, "min": 3.0},
        "bearing_od": {"type": "float", "default": 16.0, "min": 2.0},
        "bearing_id": {"type": "float", "default": 5.0, "min": 1.0},
        "bearing_width": {"type": "float", "default": 5.0, "min": 1.0},
        "flanged": {"type": "bool", "default": True},
        "flange_dia": {"type": "float", "default": 26.0, "min": 8.0},
        "flange_thickness": {"type": "float", "default": 1.5, "min": 0.4},
    }

    #: Minimum radial wall left between the bearing pocket and the pulley OD.
    MIN_WALL = 1.0

    #: Overcut used to open the bearing pocket cleanly through the bottom face
    #: (avoids a coplanar/degenerate boolean cut).
    OVERCUT = 0.5

    def _flange_thickness(self) -> float:
        """Axial flange thickness (0 when flanges are disabled)."""
        return self.parameters["flange_thickness"] if self.parameters["flanged"] else 0.0

    def _body_height(self) -> float:
        """Axial height of the pulley body between the flanges."""
        return self.parameters["width"] - 2.0 * self._flange_thickness()

    def _validate_geometry(self) -> None:
        """Reject parameter combinations that would produce a broken pulley."""
        p = self.parameters
        flanged = p["flanged"]

        # The bearing pocket must sit inside the pulley wall, leaving a sane
        # amount of material out to the running surface.
        if p["bearing_od"] >= p["outer_dia"]:
            raise ValidationError(
                "bearing_od must be less than outer_dia "
                f"(got bearing_od={p['bearing_od']}, outer_dia={p['outer_dia']})"
            )
        wall = (p["outer_dia"] - p["bearing_od"]) / 2.0
        if wall < self.MIN_WALL:
            raise ValidationError(
                f"pulley wall too thin: {(wall):.3f} mm is below the "
                f"{self.MIN_WALL} mm minimum; reduce bearing_od or increase "
                "outer_dia"
            )

        # The through-bore must be smaller than the bearing pocket it passes
        # through, or the pocket would have no seat left for the bearing.
        if p["bearing_id"] >= p["bearing_od"]:
            raise ValidationError(
                "bearing_id must be less than bearing_od "
                f"(got bearing_id={p['bearing_id']}, bearing_od={p['bearing_od']})"
            )

        if flanged:
            if p["flange_dia"] <= p["outer_dia"]:
                raise ValidationError(
                    "flange_dia must be greater than outer_dia "
                    f"(got flange_dia={p['flange_dia']}, outer_dia={p['outer_dia']})"
                )
            body_h = self._body_height()
            if body_h <= 0.0:
                raise ValidationError(
                    "width must be greater than 2 * flange_thickness when "
                    "flanges are enabled "
                    f"(got width={p['width']}, flange_thickness={p['flange_thickness']})"
                )

        # The bearing pocket is a blind recess: it must be shallower than the
        # material between the bottom face and the top flange's inner face, so
        # a retaining lip survives at the top.
        max_pocket = p["width"] - self._flange_thickness()
        if p["bearing_width"] >= max_pocket:
            raise ValidationError(
                "bearing_width must be less than width - flange_thickness so a "
                "retaining lip remains "
                f"(got bearing_width={p['bearing_width']}, "
                f"width={p['width']}, flange_thickness={self._flange_thickness()})"
            )

    @staticmethod
    def _profile(
        radius: float,
        flange_radius: float,
        height: float,
        bottom_flange: float,
        body_height: float,
    ):
        """Return the half-profile ``(radius, z)`` points for the revolved body.

        The profile lies in the XZ plane and is revolved around the Z axis.
        ``height`` is the total pulley height; ``bottom_flange`` is the axial
        thickness of each flange (identical top and bottom); ``body_height`` is
        the axial height of the body between the flanges.
        """
        top_body = bottom_flange + body_height
        return [
            (0.0, 0.0),
            (0.0, height),
            (flange_radius, height),
            (flange_radius, top_body),
            (radius, top_body),
            (radius, bottom_flange),
            (flange_radius, bottom_flange),
            (flange_radius, 0.0),
        ]

    def build(self) -> Shape:
        self._validate_geometry()

        p = self.parameters
        radius = p["outer_dia"] / 2.0
        flange_radius = p["flange_dia"] / 2.0
        height = p["width"]
        bottom_flange = self._flange_thickness()
        body_height = self._body_height()

        profile = self._profile(
            radius, flange_radius, height, bottom_flange, body_height
        ) if p["flanged"] else [
            (0.0, 0.0),
            (0.0, height),
            (radius, height),
            (radius, 0.0),
        ]
        with BuildSketch(Plane.XZ) as sketch:
            with BuildLine():
                Polyline(*profile, close=True)
            make_face()
        solid: Solid = revolve(sketch.sketch, axis=Axis.Z)  # type: ignore[assignment]

        # Through-bore along Z, spanning the full pulley height.
        bore = Cylinder(
            radius=p["bearing_id"] / 2.0,
            height=height + 2.0 * self.OVERCUT,
            align=(Align.CENTER, Align.CENTER, Align.CENTER),
        )

        # Bearing pocket opening on the bottom face: pokes slightly below z=0
        # and reaches ``bearing_width`` into the body.
        pocket = Cylinder(
            radius=p["bearing_od"] / 2.0,
            height=p["bearing_width"] + self.OVERCUT,
            align=(Align.CENTER, Align.CENTER, Align.CENTER),
        )
        pocket = self._place_z(pocket, (p["bearing_width"] - self.OVERCUT) / 2.0)

        return solid - bore - pocket

    @staticmethod
    def _place_z(shape: Shape, z: float) -> Shape:
        """Translate *shape* along the Z axis by *z* millimetres."""
        from build123d import Pos

        return Pos(0.0, 0.0, z) * shape
