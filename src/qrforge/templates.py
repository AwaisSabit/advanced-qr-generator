"""Branded templates: named style presets for QR codes.

A template is a named bundle of styling — colours, module shape,
eye shape, gradient, frame and logo — so a shop can reuse its
brand on every code. Two presets ship with QRForge: ``mugazi``
(Mugazi Kitchen) and ``ticzen`` (TICZEN). Users add their own in
a ``qrforge.toml`` file, either in the working directory or in
``~/.qrforge/qrforge.toml``:

```toml
[templates.myshop]
fill_color = "#1a5276"
back_color = "white"
module_shape = "dots"
eye_shape = "circle"
frame_text = "Scan me"
```

A template fills in the styling a command did not set itself:
any style flag given on the command line wins over the template.
"""

import tomllib
from pathlib import Path

from qrforge.dynamic import qrforge_home

BUILTIN_TEMPLATES = {
    "mugazi": {
        "fill_color": "#B03A2E",
        "back_color": "#FDF2E9",
        "module_shape": "rounded",
        "eye_shape": "rounded",
        "frame_text": "Mugazi Kitchen - Scan to order",
        "error_correction": "H",
    },
    "ticzen": {
        # Dark gold on ivory: the TICZEN brand colours, kept dark
        # on light so the code still scans.
        "fill_color": "#7C5E16",
        "back_color": "#FDFBF3",
        "module_shape": "square",
        "eye_shape": "square",
        "frame_text": "TICZEN",
        "error_correction": "H",
    },
}

TEMPLATE_FIELDS = (
    "fill_color", "back_color", "module_shape", "eye_shape",
    "gradient", "gradient_colors", "frame_text", "logo_path",
    "logo_scale", "error_correction", "box_size", "border",
)

# CLI argument name -> template field, plus the argparse default.
ARG_FIELD_MAP = {
    "fill": "fill_color",
    "back": "back_color",
    "shape": "module_shape",
    "eye_shape": "eye_shape",
    "gradient": "gradient",
    "gradient_colors": "gradient_colors",
    "frame": "frame_text",
    "logo": "logo_path",
    "logo_scale": "logo_scale",
    "error_correction": "error_correction",
    "box_size": "box_size",
    "border": "border",
}

ARG_DEFAULTS = {
    "fill": "black",
    "back": "white",
    "shape": "square",
    "eye_shape": "square",
    "gradient": None,
    "gradient_colors": None,
    "frame": None,
    "logo": None,
    "logo_scale": 0.2,
    "error_correction": "M",
    "box_size": 10,
    "border": 4,
}


def config_file_path() -> Path | None:
    """Return the ``qrforge.toml`` in use, if one exists."""
    cwd = Path.cwd() / "qrforge.toml"
    if cwd.exists():
        return cwd
    home = qrforge_home() / "qrforge.toml"
    if home.exists():
        return home
    return None


def load_config_file(path: str | Path | None = None) -> dict:
    """Load the ``[templates]`` table from a ``qrforge.toml`` file.

    Returns ``{name: {field: value}}``. Unknown fields and
    non-dict entries raise ``ValueError`` so a typo fails fast.
    """
    path = Path(path) if path else config_file_path()
    if path is None:
        return {}
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    templates = data.get("templates", {})
    if not isinstance(templates, dict):
        raise ValueError(f"{path}: [templates] must be a table.")
    for name, settings in templates.items():
        if not isinstance(settings, dict):
            raise ValueError(f"{path}: template {name!r} must be a table.")
        for field in settings:
            if field not in TEMPLATE_FIELDS:
                raise ValueError(
                    f"{path}: template {name!r} has unknown field {field!r}."
                )
    return templates


def list_templates() -> dict:
    """Return all templates: built-ins plus any from ``qrforge.toml``.

    A file template with the same name as a built-in replaces it.
    """
    merged = dict(BUILTIN_TEMPLATES)
    merged.update(load_config_file())
    return merged


def get_template(name: str) -> dict:
    """Return one template by name, or raise ``ValueError``."""
    templates = list_templates()
    try:
        return templates[name]
    except KeyError:
        raise ValueError(
            f"Unknown template {name!r}. "
            f"Available: {', '.join(sorted(templates))}."
        ) from None


def apply_template_to_args(args, template: dict) -> None:
    """Fill in style arguments from a template.

    Only arguments still at their argparse default are filled in,
    so any style flag given on the command line wins over the
    template. ``gradient_colors`` from a TOML file arrives as a
    list and is joined to the comma form the CLI expects.
    """
    if "gradient" in template and "gradient_colors" not in template:
        raise ValueError("A template gradient needs gradient_colors too.")
    for arg_name, field in ARG_FIELD_MAP.items():
        if field not in template:
            continue
        if getattr(args, arg_name, None) != ARG_DEFAULTS[arg_name]:
            continue
        value = template[field]
        if field == "gradient_colors" and isinstance(value, (list, tuple)):
            value = ",".join(str(part) for part in value)
        setattr(args, arg_name, value)


def apply_template_to_row(row: dict, template: dict) -> dict:
    """Fill in empty batch-row style columns from a template.

    Returns a new row; the original is unchanged. A row value
    wins over the template wherever the row sets one.
    """
    filled = dict(row)
    for field in TEMPLATE_FIELDS:
        if field not in template:
            continue
        if filled.get(field) in (None, ""):
            value = template[field]
            if field == "gradient_colors" and isinstance(value, (list, tuple)):
                value = ",".join(str(part) for part in value)
            filled[field] = value
    return filled
