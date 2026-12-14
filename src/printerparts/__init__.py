"""PrinterParts Toolkit — parametric 3D-printable printer parts with build123d."""

from .base import PrinterPart
from .dimensions import (
    get_part_parameters,
    get_platform_dimensions,
    load_dimensions,
    resolve_parameters,
)
from .extrusion import CornerBracket
from .schema import ValidationError, validate_parameters

__version__ = "0.1.0"

__all__ = [
    "PrinterPart",
    "CornerBracket",
    "ValidationError",
    "validate_parameters",
    "load_dimensions",
    "get_platform_dimensions",
    "get_part_parameters",
    "resolve_parameters",
]
