"""The ``PrinterPart`` abstract base class.

Every concrete part generator subclasses :class:`PrinterPart`, declares a
:mod:`~printerparts.schema` as the ``schema`` class attribute, implements
``build()``, and inherits the STEP/STL/3MF export pipeline for free.
"""

from __future__ import annotations

import abc
import os
from typing import Any, Dict, Optional

from build123d import Compound

from .schema import validate_parameters

__all__ = ["PrinterPart"]


class PrinterPart(abc.ABC):
    """Abstract base class for all parametric printer-part generators.

    Subclasses::

        class MyPart(PrinterPart):
            schema = {
                "length": {"type": "float", "required": True, "min": 1.0},
                "width":  {"type": "float", "required": True, "min": 1.0},
                "height": {"type": "float", "default": 5.0},
            }

            def build(self) -> Compound:
                ...
    """

    #: Per-part parameter schema (name -> spec).  See :mod:`printerparts.schema`.
    schema: Optional[Dict[str, Any]] = None

    def __init__(self, parameters: Dict[str, Any], *, validate: bool = True):
        """Validate/normalize *parameters* and store them on ``self.parameters``."""
        if validate:
            self.parameters = validate_parameters(parameters, self.schema)
        else:
            self.parameters = dict(parameters)
        self._compound: Optional[Compound] = None

    @abc.abstractmethod
    def build(self) -> Compound:
        """Construct and return the part geometry as a build123d ``Compound``."""
        raise NotImplementedError

    def validate_parameters(
        self, parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Validate (defaulting to ``self.parameters``) and return the normalized dict."""
        source = self.parameters if parameters is None else parameters
        return validate_parameters(source, self.schema)

    # -- export pipeline ----------------------------------------------------

    def export_step(self, path: os.PathLike | str, *, orient: bool = True) -> str:
        from .export import export_step

        return export_step(self.build(), path, orient=orient)

    def export_stl(
        self,
        path: os.PathLike | str,
        *,
        orient: bool = True,
        tolerance: float = 0.1,
        ascii_format: bool = False,
    ) -> str:
        from .export import export_stl

        return export_stl(
            self.build(),
            path,
            orient=orient,
            tolerance=tolerance,
            ascii_format=ascii_format,
        )

    def export_3mf(
        self,
        path: os.PathLike | str,
        *,
        orient: bool = True,
        tolerance: float = 0.1,
        name: Optional[str] = None,
    ) -> str:
        from .export import export_3mf

        return export_3mf(
            self.build(),
            path,
            orient=orient,
            tolerance=tolerance,
            name=name,
        )

    def export(
        self,
        path: os.PathLike | str,
        *,
        orient: bool = True,
        tolerance: float = 0.1,
    ) -> str:
        from .export import export

        return export(self.build(), path, orient=orient, tolerance=tolerance)

    def export_all(
        self,
        directory: os.PathLike | str,
        *,
        basename: Optional[str] = None,
        orient: bool = True,
        tolerance: float = 0.1,
    ) -> Dict[str, str]:
        """Write STEP, STL and 3MF in one shot; returns ``{fmt: path}``."""
        base = basename or self.__class__.__name__
        out = {}
        out["step"] = self.export_step(
            os.path.join(str(directory), base + ".step"), orient=orient
        )
        out["stl"] = self.export_stl(
            os.path.join(str(directory), base + ".stl"), orient=orient, tolerance=tolerance
        )
        out["3mf"] = self.export_3mf(
            os.path.join(str(directory), base + ".3mf"), orient=orient, tolerance=tolerance
        )
        return out
