"""Data models for QRForge: the settings that describe one QR code."""

from dataclasses import dataclass


@dataclass
class QRConfig:
    """Settings for a single QR code.

    ``data`` is the text encoded in the code. ``error_correction``
    is one of ``L`` (7% recovery), ``M`` (15%), ``Q`` (25%) or
    ``H`` (30%). Higher levels survive more damage but hold less
    data. ``box_size`` is the pixel size of one module, ``border``
    is the quiet-zone width in modules. ``fill_color`` and
    ``back_color`` are any Pillow colour (name or ``#rrggbb``).
    ``module_shape`` is one of ``square``, ``rounded``, ``dots``,
    ``gapped``, ``bars`` or ``bars-horizontal``
    (see :mod:`qrforge.styles`). ``gradient`` is one of
    ``vertical``, ``horizontal``, ``radial`` or ``square`` and
    needs ``gradient_colors`` — a pair of colours the code fades
    between. A gradient is a styling choice: heavily faded codes
    can be harder for scanners to read, so verification is the
    honest check. ``eye_shape`` is the shape of the three finder
    (eye) patterns: ``square`` (the default), ``rounded`` or
    ``circle``. ``frame_text`` adds a caption line under the code
    ("Scan me"); it is a PNG feature and does not apply to SVG.
    """

    data: str
    error_correction: str = "M"
    box_size: int = 10
    border: int = 4
    fill_color: str = "black"
    back_color: str = "white"
    module_shape: str = "square"
    logo_path: str | None = None
    logo_scale: float = 0.2
    gradient: str | None = None
    gradient_colors: tuple[str, str] | None = None
    eye_shape: str = "square"
    frame_text: str | None = None

    def __post_init__(self):
        if not self.data:
            raise ValueError("QR code data must not be empty.")
        if self.error_correction not in ("L", "M", "Q", "H"):
            raise ValueError(
                "Error correction must be one of L, M, Q or H, "
                f"got {self.error_correction!r}."
            )
        if self.box_size < 1:
            raise ValueError("Box size must be at least 1.")
        if self.border < 0:
            raise ValueError("Border must not be negative.")
        if not 0 < self.logo_scale <= 0.3:
            raise ValueError("Logo scale must be between 0 and 0.3.")
        if self.module_shape not in (
            "square", "rounded", "dots", "gapped", "bars", "bars-horizontal",
        ):
            raise ValueError(f"Unknown module shape: {self.module_shape!r}.")
        if self.gradient is not None and self.gradient not in (
            "vertical", "horizontal", "radial", "square",
        ):
            raise ValueError(
                "Gradient must be one of vertical, horizontal, radial "
                f"or square, got {self.gradient!r}."
            )
        if self.gradient is not None and not self.gradient_colors:
            raise ValueError("A gradient needs two colours (gradient_colors).")
        if self.gradient is None and self.gradient_colors:
            raise ValueError("gradient_colors needs a gradient to go with it.")
        if self.eye_shape not in ("square", "rounded", "circle"):
            raise ValueError(
                "Eye shape must be one of square, rounded or circle, "
                f"got {self.eye_shape!r}."
            )
        if self.frame_text is not None and not self.frame_text.strip():
            raise ValueError("A frame caption must not be empty.")

