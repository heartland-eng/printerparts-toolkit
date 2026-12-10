"""Minimal, runnable example of the PrinterParts toolkit.

Builds a trivial part, then exports it to STEP, STL and 3MF with
print-optimized orientation (flat face down, seated on the build plate).

Run from the repo root::

    python examples/trivial_part.py
"""

import os

from build123d import Box, BuildPart, Compound

from printerparts import PrinterPart
from printerparts.dimensions import resolve_parameters


class Block(PrinterPart):
    """A rectangular block — the simplest possible concrete part.

    Its parameters map 1:1 onto the ``bed_frame`` dimension block in the
    bundled YAML database, so the example can resolve them end-to-end.
    """

    schema = {
        "width": {"type": "float", "required": True, "min": 1.0},
        "depth": {"type": "float", "required": True, "min": 1.0},
        "height": {"type": "float", "required": True, "min": 1.0},
    }

    def build(self) -> Compound:
        with BuildPart() as part:
            Box(
                self.parameters["width"],
                self.parameters["depth"],
                self.parameters["height"],
            )
        return part.part


def main() -> None:
    # Resolve parameters from the YAML dimension database, filtered by the
    # part's schema so only schema keys survive.
    params = resolve_parameters("voron", "v0", "bed_frame", schema=Block.schema)
    print("resolved parameters:", params)

    block = Block(params)
    solid = block.build()
    print(f"built {type(solid).__name__}: volume={solid.volume:.2f} mm^3")

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)

    paths = block.export_all(out_dir, basename="block")
    for fmt, path in paths.items():
        print(f"  wrote {fmt}: {path}")


if __name__ == "__main__":
    main()
