"""Parametric idler pulley — runnable example.

Builds a 625ZZ-bearing idler pulley, resolves its dimensions from the bundled
YAML database, then exports STEP, STL and 3MF with print-optimized orientation.

Run from the repo root::

    python examples/idler_pulley.py
"""

import os

from printerparts.dimensions import resolve_parameters
from printerparts.pulleys import IdlerPulley


def main() -> None:
    params = resolve_parameters("voron", "v2", "idler_pulley", schema=IdlerPulley.schema)
    print("resolved parameters:", params)

    pulley = IdlerPulley(params)
    solid = pulley.build()
    print(f"built pulley: volume={solid.volume:.2f} mm^3, valid={solid.is_valid}")

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)

    paths = pulley.export_all(out_dir, basename="idler_pulley")
    for fmt, path in paths.items():
        print(f"  wrote {fmt}: {path}")


if __name__ == "__main__":
    main()
