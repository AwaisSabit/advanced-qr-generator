"""Tests for branded templates and qrforge.toml support."""

import argparse

import pytest

from qrforge.templates import (
    apply_template_to_args,
    apply_template_to_row,
    get_template,
    list_templates,
    load_config_file,
)


def test_builtin_templates_exist():
    templates = list_templates()
    assert "mugazi" in templates
    assert "ticzen" in templates
    assert templates["mugazi"]["fill_color"] == "#B03A2E"
    assert templates["ticzen"]["fill_color"] == "#7C5E16"


def test_get_template_unknown_raises():
    with pytest.raises(ValueError, match="Unknown template"):
        get_template("no-such-shop")


def test_load_config_file_from_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "qrforge.toml").write_text(
        '[templates.corner]\n'
        'fill_color = "#1a5276"\n'
        'module_shape = "dots"\n'
        'frame_text = "Corner Shop"\n',
        encoding="utf-8",
    )
    templates = list_templates()
    assert templates["corner"]["fill_color"] == "#1a5276"
    assert templates["corner"]["module_shape"] == "dots"
    assert templates["corner"]["frame_text"] == "Corner Shop"
    # Built-ins are still there.
    assert "mugazi" in templates


def test_load_config_file_rejects_unknown_field(tmp_path):
    path = tmp_path / "qrforge.toml"
    path.write_text(
        '[templates.bad]\nfill_colour = "#111111"\n', encoding="utf-8"
    )
    with pytest.raises(ValueError, match="unknown field"):
        load_config_file(path)


def _args(**overrides):
    args = argparse.Namespace(
        fill="black", back="white", shape="square", eye_shape="square",
        gradient=None, gradient_colors=None, frame=None, logo=None,
        logo_scale=0.2, error_correction="M", box_size=10, border=4,
    )
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


def test_apply_template_fills_defaults():
    args = _args()
    apply_template_to_args(args, get_template("mugazi"))
    assert args.fill == "#B03A2E"
    assert args.back == "#FDF2E9"
    assert args.shape == "rounded"
    assert args.frame == "Mugazi Kitchen - Scan to order"
    assert args.error_correction == "H"


def test_apply_template_explicit_flag_wins():
    args = _args(fill="#000000")
    apply_template_to_args(args, get_template("mugazi"))
    assert args.fill == "#000000"
    assert args.back == "#FDF2E9"


def test_apply_template_gradient_list_joined():
    args = _args()
    apply_template_to_args(
        args, {"gradient": "vertical", "gradient_colors": ["#111111", "#222222"]}
    )
    assert args.gradient == "vertical"
    assert args.gradient_colors == "#111111,#222222"


def test_apply_template_gradient_without_colours_rejected():
    args = _args()
    with pytest.raises(ValueError, match="gradient_colors"):
        apply_template_to_args(args, {"gradient": "vertical"})


def test_apply_template_to_row():
    row = {"type": "text", "data": "hello", "fill_color": "#000000"}
    filled = apply_template_to_row(row, get_template("ticzen"))
    assert filled["fill_color"] == "#000000"
    assert filled["back_color"] == "#FDFBF3"
    assert filled["frame_text"] == "TICZEN"
    # The original row is unchanged.
    assert "back_color" not in row
