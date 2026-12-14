"""Parametric extrusion corner bracket — runnable example.

Builds a 4040-style corner bracket, resolves its dimensions from the bundled
YAML database, then exports STEP, STL and 3MF with print-optimized
orientation.

Run from the repo root::

    python examples/corner_bracket.py
"""

import os

from printerparts.extrusion import CornerBracket
from printerparts.dimensions import resolve_parameters


def main() -> None:
    params = resolve_parameters("voron", "v2", "corner_bracket", schema=CornerBracket.schema)
    print("resolved parameters:", params)

    bracket = CornerBracket(params)
    solid = bracket.build()
    print(f"built bracket: volume={solid.volume:.2f} mm^3, valid={solid.is_valid}")

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)

    paths = bracket.export_all(out_dir, basename="corner_bracket")
    for fmt, path in paths.items():
        print(f"  wrote {fmt}: {path}")


if __name__ == "__main__":
    main()
