"""Tests for self-verification: generated codes must scan back."""

from qrforge import QRConfig, verify_config, verify_generated
from qrforge.verify import verify_qr_image


def test_verify_config_plain_code_passes():
    passed, decoded = verify_config(QRConfig("https://example.com"))
    assert passed is True
    assert decoded == "https://example.com"


def test_verify_config_rounded_modules_pass():
    passed, decoded = verify_config(
        QRConfig("https://example.com", module_shape="rounded")
    )
    assert passed is True
    assert decoded == "https://example.com"


def test_verify_qr_image_wrong_expected_fails_but_reports_decoded(tmp_path):
    from qrforge import save_qr

    path = tmp_path / "code.png"
    save_qr(QRConfig("https://example.com"), path)
    passed, decoded = verify_qr_image(path, "https://other.com")
    assert passed is False
    assert decoded == "https://example.com"


def test_verify_qr_image_blank_image_fails(tmp_path):
    from PIL import Image

    path = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(path)
    passed, decoded = verify_qr_image(path, "https://example.com")
    assert passed is False
    assert decoded is None


def test_verify_generated_saves_and_passes(tmp_path):
    path, passed = verify_generated(
        QRConfig("https://example.com"), tmp_path / "code.png"
    )
    assert path.exists()
    assert passed is True


def test_verify_reports_honest_result_for_styled_code(tmp_path):
    # A heavily styled code is best-effort: the result must be a
    # real boolean from an actual decode attempt, never assumed.
    config = QRConfig(
        "https://example.com",
        module_shape="dots",
        gradient="radial",
        gradient_colors=("#7b2d8b", "#e67e22"),
        eye_shape="circle",
    )
    passed, decoded = verify_config(config)
    assert isinstance(passed, bool)
    if passed:
        assert decoded == "https://example.com"
