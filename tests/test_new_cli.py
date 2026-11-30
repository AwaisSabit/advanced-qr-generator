"""Tests for the v2 CLI subcommands: read, verify, geo, event,
WhatsApp, UPI and payment."""

from qrforge import QRConfig, save_qr
from qrforge.cli import main


def _make_qr(tmp_path, name, data):
    path = tmp_path / name
    save_qr(QRConfig(data), path)
    return path


def test_cli_read_prints_decoded_text(tmp_path, capsys):
    path = _make_qr(tmp_path, "site.png", "https://example.com")
    assert main(["read", str(path)]) == 0
    assert capsys.readouterr().out.strip() == "https://example.com"


def test_cli_read_blank_image_exits_one(tmp_path, capsys):
    from PIL import Image

    path = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(path)
    assert main(["read", str(path)]) == 1
    assert "No QR code found" in capsys.readouterr().err


def test_cli_read_missing_file_exits_two(tmp_path):
    assert main(["read", str(tmp_path / "missing.png")]) == 2


def test_cli_verify_pass_exits_zero(tmp_path, capsys):
    path = _make_qr(tmp_path, "site.png", "https://example.com")
    assert main(["verify", str(path), "https://example.com"]) == 0
    assert "PASS" in capsys.readouterr().out


def test_cli_verify_fail_exits_one(tmp_path, capsys):
    path = _make_qr(tmp_path, "site.png", "https://example.com")
    assert main(["verify", str(path), "https://other.com"]) == 1
    assert "FAIL" in capsys.readouterr().err


def test_cli_geo_writes_png(tmp_path):
    out = tmp_path / "place.png"
    assert main([
        "geo", "--lat", "31.5204", "--lon", "74.3587",
        "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_geo_bad_latitude_exits_two(tmp_path):
    assert main([
        "geo", "--lat", "200", "--lon", "74.3587",
        "--output", str(tmp_path / "x.png"),
    ]) == 2


def test_cli_event_writes_png(tmp_path):
    out = tmp_path / "dinner.png"
    assert main([
        "event", "--title", "Family dinner",
        "--start", "20261225T190000", "--end", "20261225T210000",
        "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_whatsapp_writes_png(tmp_path):
    out = tmp_path / "chat.png"
    assert main([
        "whatsapp", "+92 300 1234567", "--message", "Hello!",
        "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_upi_writes_png(tmp_path):
    out = tmp_path / "pay.png"
    assert main([
        "upi", "--payee-id", "mugazi@okhdfc", "--name", "Mugazi Kitchen",
        "--amount", "250", "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_payment_writes_png(tmp_path):
    out = tmp_path / "pay.png"
    assert main([
        "payment", "https://example.com/pay/123", "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_gradient_and_frame_options(tmp_path):
    out = tmp_path / "styled.png"
    assert main([
        "generate", "https://example.com",
        "--gradient", "vertical",
        "--gradient-colors", "#1a5276,#2980b9",
        "--eye-shape", "circle",
        "--frame", "Scan me",
        "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_gradient_without_colours_exits_two(tmp_path):
    assert main([
        "generate", "https://example.com", "--gradient", "vertical",
        "--output", str(tmp_path / "x.png"),
    ]) == 2
