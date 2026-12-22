"""Parametric T-slot t-nut — runnable example.

Builds a 2020-style t-nut (M3 hex-nut trap), resolves its dimensions from the
bundled YAML database, then exports STEP, STL and 3MF with print-optimized
orientation.

Run from the repo root::

    python examples/t_slot_nut.py
"""

import os

from printerparts.fasteners import TSlotNut
from printerparts.dimensions import resolve_parameters


def main() -> None:
    params = resolve_parameters("voron", "v2", "t_slot_nut", schema=TSlotNut.schema)
    print("resolved parameters:", params)

    nut = TSlotNut(params)
    solid = nut.build()
    print(f"built t-nut: volume={solid.volume:.2f} mm^3, valid={solid.is_valid}")

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)

    paths = nut.export_all(out_dir, basename="t_slot_nut")
    for fmt, path in paths.items():
        print(f"  wrote {fmt}: {path}")


if __name__ == "__main__":
    main()
