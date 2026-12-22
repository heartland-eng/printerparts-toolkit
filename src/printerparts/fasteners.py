"""T-slot t-nut — a parametric drop-in nut for extruded aluminium profiles
(2020/3030/4040 and friends).

A t-nut drops into an extrusion's T-slot channel, then a screw driven from the
opposite side threads into a nut that is captured in a hexagonal pocket on the
slot-facing face.  The geometry is a simple ``T`` cross-section extruded along
the slot axis: a wide *flange* that sits in the channel's base and a narrow
*stem* that rises through the slot opening.

Every dimension is a named, bounded millimetre parameter.  The nut pocket is a
hexagon sized across-flats so a standard hex nut presses in (and is retained by
the slot walls once the screw is tightened).

All dimensions are millimetres and declared as named, bounded parameters.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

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

__all__ = ["TSlotNut"]


class TSlotNut(PrinterPart):
    """A parametric T-slot t-nut with an optional hex-nut trap pocket.

    Parameters (all millimetres unless noted):

    ``length`` (float, required)
        Length of the nut along the slot axis.
    ``flange_width`` (float, required)
        Width of the flange — the wide part that sits in the slot channel's
        base.  Must be larger than ``stem_width``.
    ``flange_thickness`` (float, required)
        Height of the flange (the base slab of the ``T``).
    ``stem_width`` (float, required)
        Width of the stem — passes through the slot opening.  Must be less
        than or equal to ``flange_width``.
    ``stem_height`` (float, required)
        Height of the stem above the flange (the tall part of the ``T``).
    ``screw_dia`` (float, default 3.4)
        Clearance-hole diameter for the screw (3.4 mm passes an M3).
    ``nut_af`` (float, default 5.5)
        Across-flats dimension of the captured hex nut (5.5 mm is an M3 nut).
    ``nut_depth`` (float, default 2.4)
        Depth of the hex nut pocket measured up from the flange's outer face.
    ``nut_clearance`` (float, default 0.15)
        Extra clearance added to the hex pocket across-flats so the nut slides
        in without binding.
    ``nut_trap`` (bool, default True)
        When True, cut the hex nut pocket into the flange's slot-facing face.

    The part is watertight and oriented flat-face-down on export, so it prints
    directly without supports for typical parameter sets.

    Example::

        from printerparts.fasteners import TSlotNut

        nut = TSlotNut({"length": 12, "flange_width": 8,
                        "flange_thickness": 3, "stem_width": 6,
                        "stem_height": 4})
        nut.export_all("out/", basename="t_slot_nut")
    """

    schema: Dict[str, Any] = {
        "length": {"type": "float", "required": True, "min": 4.0},
        "flange_width": {"type": "float", "required": True, "min": 4.0},
        "flange_thickness": {"type": "float", "required": True, "min": 0.5},
        "stem_width": {"type": "float", "required": True, "min": 1.0},
        "stem_height": {"type": "float", "required": True, "min": 0.5},
        "screw_dia": {"type": "float", "default": 3.4, "min": 0.5},
        "nut_af": {"type": "float", "default": 5.5, "min": 2.0},
        "nut_depth": {"type": "float", "default": 2.4, "min": 0.5},
        "nut_clearance": {"type": "float", "default": 0.15, "min": 0.0},
        "nut_trap": {"type": "bool", "default": True},
    }

    def _validate_geometry(self) -> None:
        """Reject parameter combinations that would produce a broken nut."""
        p = self.parameters

        # The stem must not be wider than the flange it rises from; the T shape
        # would invert and the nut would not sit in the slot.
        if p["stem_width"] > p["flange_width"]:
            raise ValidationError(
                "stem_width must not exceed flange_width "
                f"(got stem_width={p['stem_width']}, flange_width={p['flange_width']})"
            )

        # The screw clearance hole must fit within the stem cross-section;
        # otherwise the hole breaks through the stem walls.
        if p["screw_dia"] >= p["stem_width"]:
            raise ValidationError(
                "screw_dia must be less than stem_width "
                f"(got screw_dia={p['screw_dia']}, stem_width={p['stem_width']})"
            )

        if not p["nut_trap"]:
            return

        # The screw must be smaller than the nut bore, or the captured nut
        # would fall through for the screw it is meant to hold.
        if p["screw_dia"] >= p["nut_af"]:
            raise ValidationError(
                "screw_dia must be less than nut_af "
                f"(got screw_dia={p['screw_dia']}, nut_af={p['nut_af']})"
            )

        # The pocket must be a blind recess inside the flange: shallower than
        # the flange is thick.
        if p["nut_depth"] >= p["flange_thickness"]:
            raise ValidationError(
                "nut_depth must be less than flange_thickness "
                f"(got nut_depth={p['nut_depth']}, flange_thickness={p['flange_thickness']})"
            )

        circum = self._hex_circumradius(p["nut_af"], p["nut_clearance"])

        # The hex pocket's circumscribed corner-to-centre radius must clear the
        # flange's half-width (otherwise the pocket breaks the flange walls).
        if circum >= p["flange_width"] / 2.0:
            raise ValidationError(
                "nut_af (plus clearance) is too large for flange_width: "
                "the hex pocket (corner radius "
                f"{circum:.3f}) does not fit half the flange width "
                f"({p['flange_width'] / 2.0:.3f})"
            )

        # The pocket must also fit along the nut's length.
        if p["nut_af"] + p["nut_clearance"] > p["length"]:
            raise ValidationError(
                "nut_af (plus clearance) must not exceed length "
                f"(got nut_af={p['nut_af']}, clearance={p['nut_clearance']}, "
                f"length={p['length']})"
            )

    @staticmethod
    def _hex_circumradius(across_flats: float, clearance: float) -> float:
        """Corner-to-centre radius of a hexagon with the given across-flats."""
        return (across_flats + clearance) / math.sqrt(3.0)

    def _hexagon(self, across_flats: float, clearance: float) -> List[Tuple[float, float]]:
        """Return the 6 (x, y) vertices of a hexagon with flats on the axes."""
        r = self._hex_circumradius(across_flats, clearance)
        return [
            (r * math.cos(math.radians(30.0) + i * math.pi / 3.0),
             r * math.sin(math.radians(30.0) + i * math.pi / 3.0))
            for i in range(6)
        ]

    def build(self) -> Shape:
        self._validate_geometry()

        p = self.parameters
        length = p["length"]
        flange_w = p["flange_width"]
        flange_t = p["flange_thickness"]
        stem_w = p["stem_width"]
        stem_h = p["stem_height"]
        total_h = flange_t + stem_h
        screw_r = p["screw_dia"] / 2.0
        nut_trap = p["nut_trap"]
        rot_y = Rot(-90, 0, 0)  # Z-axis -> +Y-axis

        # T cross-section in the sketch XY plane: flange along the base (Y=0),
        # stem rising from its centre.  Extrusion runs along Z (= slot axis).
        stem_x0 = (flange_w - stem_w) / 2.0
        stem_x1 = (flange_w + stem_w) / 2.0
        outline = [
            (0.0, 0.0),
            (flange_w, 0.0),
            (flange_w, flange_t),
            (stem_x1, flange_t),
            (stem_x1, total_h),
            (stem_x0, total_h),
            (stem_x0, flange_t),
            (0.0, flange_t),
        ]

        with BuildPart() as part:
            with BuildSketch():
                with BuildLine():
                    Polyline(*outline, close=True)
                make_face()
            extrude(amount=length)
        solid: Solid = part.part  # type: ignore[assignment]

        # Through clearance hole along Y (flange -> stem axis), centred on the
        # stem/flange centre and spanning the full height.
        clearance = Cylinder(
            radius=screw_r,
            height=total_h,
            align=(Align.CENTER, Align.CENTER, Align.CENTER),
        )
        clearance = Pos(flange_w / 2.0, total_h / 2.0, length / 2.0) * rot_y * clearance

        cutters: List[Shape] = [clearance]

        if nut_trap:
            # Hex nut pocket opening on the flange's slot-facing (bottom) face.
            hex_pts = self._hexagon(p["nut_af"], p["nut_clearance"])
            with BuildPart() as pocket:
                with BuildSketch():
                    with BuildLine():
                        Polyline(*hex_pts, close=True)
                    make_face()
                extrude(amount=p["nut_depth"])
            pocket_prism: Solid = pocket.part  # type: ignore[assignment]
            # Rotate the Z-axis prism to run along Y, then nudge it 0.5 mm
            # below the flange face so the recess opens cleanly through it
            # (avoids a coplanar/degenerate cut).
            pocket_prism = Pos(flange_w / 2.0, -0.5, length / 2.0) * rot_y * pocket_prism
            cutters.append(pocket_prism)

        for cutter in cutters:
            solid = solid - cutter

        return solid
