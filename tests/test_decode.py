"""Tests for QR decoding: reading codes back from image files."""

from datetime import datetime

import pytest
from PIL import Image

from qrforge import QRConfig, decode_qr_image, save_qr
from qrforge.decode import decode_qr_image_bytes, decode_qr_image_multi


def _make_qr(tmp_path, name, data, **config_kwargs):
    path = tmp_path / name
    save_qr(QRConfig(data, **config_kwargs), path)
    return path


def test_decode_round_trip_text(tmp_path):
    path = _make_qr(tmp_path, "hello.png", "Hello, world!")
    assert decode_qr_image(path) == "Hello, world!"


def test_decode_round_trip_url(tmp_path):
    path = _make_qr(tmp_path, "site.png", "https://example.com")
    assert decode_qr_image(path) == "https://example.com"


def test_decode_round_trip_wifi_payload(tmp_path):
    from qrforge.payloads import wifi_payload

    payload = wifi_payload("MyHomeWiFi", "secret123")
    path = _make_qr(tmp_path, "wifi.png", payload)
    assert decode_qr_image(path) == payload


def test_decode_round_trip_all_error_levels(tmp_path):
    for level in ("L", "M", "Q", "H"):
        path = _make_qr(tmp_path, f"level-{level}.png", "level test",
                        error_correction=level)
        assert decode_qr_image(path) == "level test"


def test_decode_blank_image_returns_none(tmp_path):
    path = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(path)
    assert decode_qr_image(path) is None


def test_decode_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        decode_qr_image("/tmp/qrforge-definitely-missing.png")


def test_decode_bad_bytes_raise_value_error():
    with pytest.raises(ValueError):
        decode_qr_image_bytes(b"this is not an image at all")


def test_decode_multi_returns_list(tmp_path):
    path = _make_qr(tmp_path, "one.png", "only one")
    found = decode_qr_image_multi(path)
    assert found == ["only one"]


def test_decode_multi_blank_returns_empty_list(tmp_path):
    path = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(path)
    assert decode_qr_image_multi(path) == []


def test_decode_multi_two_codes_side_by_side(tmp_path):
    first = _make_qr(tmp_path, "a.png", "first code")
    second = _make_qr(tmp_path, "b.png", "second code")
    with Image.open(first) as a, Image.open(second) as b:
        combined = Image.new("RGB", (a.width + b.width, a.height), "white")
        combined.paste(a, (0, 0))
        combined.paste(b, (a.width, 0))
    path = tmp_path / "two.png"
    combined.save(path)
    found = decode_qr_image_multi(path)
    assert sorted(found) == ["first code", "second code"]
