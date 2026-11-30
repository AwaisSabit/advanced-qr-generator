"""Styling for QR codes: colours, module shapes and eye shapes.

Styling is rendered with ``qrcode``'s ``StyledPilImage`` factory, so
the encoding stays exactly the same — only the look changes. A code
styled with dots or rounded modules still scans like the plain one.
"""

from PIL import ImageColor, ImageDraw
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import (
    HorizontalGradiantColorMask,
    RadialGradiantColorMask,
    SolidFillColorMask,
    SquareGradiantColorMask,
    VerticalGradiantColorMask,
)
from qrcode.image.styles.moduledrawers import (
    CircleModuleDrawer,
    GappedSquareModuleDrawer,
    HorizontalBarsDrawer,
    RoundedModuleDrawer,
    SquareModuleDrawer,
    VerticalBarsDrawer,
)

MODULE_DRAWERS = {
    "square": SquareModuleDrawer,
    "rounded": RoundedModuleDrawer,
    "dots": CircleModuleDrawer,
    "gapped": GappedSquareModuleDrawer,
    "bars": VerticalBarsDrawer,
    "bars-horizontal": HorizontalBarsDrawer,
}

# The qrcode library spells these "Gradiant" — that is its name,
# not a typo in this file.
GRADIENT_MASKS = {
    "vertical": VerticalGradiantColorMask,
    "horizontal": HorizontalGradiantColorMask,
    "radial": RadialGradiantColorMask,
    "square": SquareGradiantColorMask,
}

EYE_SHAPES = ("square", "rounded", "circle")

def validate_color(color: str) -> tuple[int, int, int]:
    """Check that ``color`` is a Pillow colour name or ``#rrggbb`` value.

    Returns the colour as an ``(r, g, b)`` tuple — the form the
    ``qrcode`` colour mask needs (it does not accept colour names).
    Raises ``ValueError`` for anything Pillow cannot understand, so
    a typo fails fast instead of producing a broken image.
    """
    try:
        return ImageColor.getrgb(color)
    except ValueError:
        raise ValueError(f"Not a valid colour: {color!r}.") from None


def get_module_drawer(name: str):
    """Return the module drawer class for ``name``."""
    try:
        return MODULE_DRAWERS[name]
    except KeyError:
        raise ValueError(
            f"Unknown module shape {name!r}. "
            f"Choose one of: {', '.join(sorted(MODULE_DRAWERS))}."
        ) from None


def get_color_mask(config):
    """Return the colour mask for ``config``.

    A gradient fades between the two ``gradient_colors`` (first to
    second, top to bottom for ``vertical``, left to right for
    ``horizontal``, centre to edge for ``radial``/``square``).
    Without a gradient the mask is a solid fill colour.
    """
    back = validate_color(config.back_color)
    if config.gradient is None:
        return SolidFillColorMask(
            back_color=back,
            front_color=validate_color(config.fill_color),
        )
    first, second = (validate_color(c) for c in config.gradient_colors)
    return GRADIENT_MASKS[config.gradient](back, first, second)


def _draw_eye(draw, x0: float, y0: float, size: float,
              fill: tuple, back: tuple, shape: str) -> None:
    """Draw one finder (eye) pattern: a 7-module dark ring, a
    5-module light ring and a 3-module dark centre."""
    module = size / 7
    if shape == "circle":
        draw.ellipse([x0, y0, x0 + size, y0 + size], fill=fill)
        draw.ellipse([x0 + module, y0 + module,
                      x0 + 6 * module, y0 + 6 * module], fill=back)
        draw.ellipse([x0 + 2 * module, y0 + 2 * module,
                      x0 + 5 * module, y0 + 5 * module], fill=fill)
    else:  # rounded
        draw.rounded_rectangle([x0, y0, x0 + size, y0 + size],
                               radius=module, fill=fill)
        draw.rounded_rectangle([x0 + module, y0 + module,
                                x0 + 6 * module, y0 + 6 * module],
                               radius=module * 0.7, fill=back)
        draw.rounded_rectangle([x0 + 2 * module, y0 + 2 * module,
                                x0 + 5 * module, y0 + 5 * module],
                               radius=module * 0.5, fill=fill)


def apply_eye_shape(image, matrix, config):
    """Redraw the three finder patterns with the chosen eye shape.

    The ``qrcode`` library (8.2) has no eye-pattern drawers, so
    the finder patterns are redrawn on top of the rendered image.
    ``matrix`` is the module grid from ``qr.get_matrix()``
    (including the border quiet zone). ``square`` is the library
    default and is left untouched. With a gradient the eyes use
    the first gradient colour, so they stay solid and scannable.
    """
    if config.eye_shape == "square":
        return image
    rows = len(matrix)
    cols = len(matrix[0])
    module = image.width / cols
    border = config.border
    fill = validate_color(
        config.gradient_colors[0] if config.gradient else config.fill_color
    )
    back = validate_color(config.back_color)
    draw = ImageDraw.Draw(image)
    corners = [
        (border, border),
        (cols - border - 7, border),
        (border, rows - border - 7),
    ]
    for col0, row0 in corners:
        _draw_eye(draw, col0 * module, row0 * module, 7 * module,
                  fill, back, config.eye_shape)
    return image


def styled_image(qr, config):
    """Render an already-built ``qrcode.QRCode`` as a styled image.

    Uses the module shape from ``config`` and a solid or gradient
    colour mask for the fill and background colours. The finder
    patterns are then redrawn with the chosen eye shape (see
    :func:`apply_eye_shape`).
    """
    image = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=get_module_drawer(config.module_shape)(),
        color_mask=get_color_mask(config),
    ).convert("RGB")
    return apply_eye_shape(image, qr.get_matrix(), config)
