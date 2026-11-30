"""Tests for the v2 styles: gradients, finder eyes and frames."""

import pytest
from PIL import Image

from qrforge import QRConfig, generate_image, save_qr, verify_config
from qrforge.frame import add_frame


def test_gradient_produces_many_colours(tmp_path):
    config = QRConfig(
        "https://example.com",
        gradient="vertical",
        gradient_colors=("#1a5276", "#2980b9"),
    )
    image = generate_image(config)
    colours = image.getcolors(maxcolors=1000000)
    assert colours is not None and len(colours) > 10


def test_all_gradient_directions_render(tmp_path):
    for direction in ("vertical", "horizontal", "radial", "square"):
        config = QRConfig(
            "https://example.com",
            gradient=direction,
            gradient_colors=("#1a5276", "#e67e22"),
        )
        image = generate_image(config)
        assert image.size[0] > 0


def test_gradient_without_colours_is_rejected():
    with pytest.raises(ValueError, match="two colours"):
        QRConfig("https://example.com", gradient="vertical")


def test_colours_without_gradient_are_rejected():
    with pytest.raises(ValueError, match="gradient"):
        QRConfig("https://example.com", gradient_colors=("#111111", "#222222"))


def test_unknown_gradient_is_rejected():
    with pytest.raises(ValueError, match="Gradient"):
        QRConfig("https://example.com", gradient="diagonal",
                 gradient_colors=("#111111", "#222222"))


def test_gradient_code_still_verifies():
    config = QRConfig(
        "https://example.com",
        gradient="vertical",
        gradient_colors=("#1a5276", "#2980b9"),
    )
    passed, decoded = verify_config(config)
    assert passed is True
    assert decoded == "https://example.com"


def test_eye_shapes_render_and_verify():
    for shape in ("rounded", "circle"):
        config = QRConfig(
            "https://example.com", module_shape="dots", eye_shape=shape
        )
        passed, decoded = verify_config(config)
        assert passed is True
        assert decoded == "https://example.com"


def test_square_eye_is_the_default_and_verifies():
    config = QRConfig("https://example.com")
    assert config.eye_shape == "square"
    passed, _ = verify_config(config)
    assert passed is True


def test_unknown_eye_shape_is_rejected():
    with pytest.raises(ValueError, match="Eye shape"):
        QRConfig("https://example.com", eye_shape="triangle")


def test_frame_adds_a_caption_strip(tmp_path):
    config = QRConfig("https://example.com")
    plain = generate_image(config)
    framed = generate_image(QRConfig("https://example.com", frame_text="Scan me"))
    assert framed.size[0] == plain.size[0]
    assert framed.size[1] > plain.size[1]


def test_frame_caption_is_drawn(tmp_path):
    config = QRConfig("https://example.com", frame_text="Scan me")
    image = generate_image(config)
    plain = generate_image(QRConfig("https://example.com"))
    # The caption strip is not blank: it holds dark text pixels.
    strip = image.crop((0, plain.height, image.width, image.height))
    colours = strip.getcolors(maxcolors=1000000)
    assert colours is not None
    assert any(count > 0 and rgb != (255, 255, 255) for count, rgb in colours)


def test_framed_code_still_verifies():
    passed, decoded = verify_config(
        QRConfig("https://example.com", frame_text="Scan me")
    )
    assert passed is True
    assert decoded == "https://example.com"


def test_empty_frame_caption_is_rejected():
    with pytest.raises(ValueError):
        QRConfig("https://example.com", frame_text="   ")
    with pytest.raises(ValueError):
        add_frame(Image.new("RGB", (100, 100), "white"), "  ")
