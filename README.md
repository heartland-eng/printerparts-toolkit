# PrinterParts Toolkit

A Python toolkit for generating 3D-printable printer parts with [build123d](https://github.com/gumyr/build123d).

## Features

- **Parametric part generation** — every part subclasses a single abstract base
  class and declares a parameter schema.
- **Schema validation** — named parameters are type-checked, coerced, and
  bounded against a per-part schema with defaults.
- **YAML dimension database** — printer dimensions live in one YAML file
  (`platform -> model -> part -> parameter overrides`) and are loaded as
  validated dicts.
- **Export pipeline** — STEP, STL, and 3MF output with print-optimized
  orientation (largest flat face auto-rotated down and seated on Z=0).

## Installation

```bash
pip install printerparts-toolkit
```

## Usage

```python
from build123d import Box, BuildPart, Compound
from printerparts import PrinterPart


class MyBlock(PrinterPart):
    schema = {
        "length": {"type": "float", "required": True, "min": 1.0},
        "width":  {"type": "float", "required": True, "min": 1.0},
        "height": {"type": "float", "default": 5.0},
    }

    def build(self) -> Compound:
        with BuildPart() as part:
            Box(self.parameters["length"],
                self.parameters["width"],
                self.parameters["height"])
        return part.part


part = MyBlock({"length": 50, "width": 30, "height": 20})   # height default omitted

compound = part.build()

part.export_step("my_block.step")
part.export_stl("my_block.stl")
part.export_3mf("my_block.3mf")
# or all three at once:
paths = part.export_all("out/", basename="my_block")
```

Every export applies print-optimized orientation: the part's widest flat face
is rotated to point down and lowered onto the build plate.

## Included parts

- **`CornerBracket`** (`printerparts.extrusion.CornerBracket`) — a parametric
  right-angle bracket for joining extruded aluminium profiles. Equal legs with
  evenly spaced screw slots; every slot is a counterbored clearance hole so an
  M5 socket-head screw sits flush while its shank engages a t-nut in the slot.

  ```python
  from printerparts import CornerBracket

  bracket = CornerBracket({"arm_length": 40, "width": 25, "thickness": 5})
  bracket.export_all("out/", basename="corner_bracket")   # STEP + STL + 3MF
  ```

  See `examples/corner_bracket.py` for a dimension-database-driven run.

## Dimension database

Dimensions are stored in `src/printerparts/dimensions.yaml`:

```yaml
dimensions:
  defaults:            # global fallbacks
    tolerance: 0.1
  voron:
    v2:
      parameters:      # model-wide defaults
        wall_thickness: 2.0
      parts:           # per-part overrides
        bed_frame:
          width: 300
          depth: 300
          height: 20
```

Load and resolve them:

```python
from printerparts import load_dimensions, get_part_parameters, resolve_parameters

dims = load_dimensions()                       # -> dict of platforms
params = get_part_parameters("voron", "v2", "bed_frame")
resolved = resolve_parameters("voron", "v2", "bed_frame")  # defaults -> model -> part
```

## Development

```bash
git clone https://github.com/HeartlandAutomation/printerparts-toolkit.git
cd printerparts-toolkit
pip install -e ".[dev]"
pytest tests/
```

## Contributing

Contributions are welcome — please open a Pull Request.
