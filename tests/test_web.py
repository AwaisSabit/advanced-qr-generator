"""Tests for the Flask web demo, using the test client."""

import io
import zipfile

import pytest
from PIL import Image

from qrforge import QRConfig, save_qr
from qrforge.dynamic import create_record, list_records, resolve_record
from qrforge.scans import read_scans
from qrforge.web import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("QRFORGE_HOME", str(tmp_path / "home"))
    return create_app().test_client()


def _qr_bytes(data="https://example.com"):
    from qrforge.generator import generate_image

    buffer = io.BytesIO()
    generate_image(QRConfig(data)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"QRForge" in response.data
    assert b"/generate" in response.data
    assert b"/dynamic" in response.data


def test_generate_get(client):
    assert client.get("/generate").status_code == 200


def test_generate_post_text_shows_image_and_verified(client):
    response = client.post(
        "/generate", data={"kind": "text", "data": "https://example.com"}
    )
    assert response.status_code == 200
    assert b"data:image/png;base64" in response.data
    assert b"Verified" in response.data


def test_generate_post_wifi(client):
    response = client.post(
        "/generate",
        data={"kind": "wifi", "ssid": "Home", "password": "secret123"},
    )
    assert response.status_code == 200
    assert b"data:image/png;base64" in response.data


def test_generate_post_with_mugazi_template(client):
    response = client.post(
        "/generate",
        data={"kind": "text", "data": "https://example.com", "template": "mugazi"},
    )
    assert response.status_code == 200
    assert b"data:image/png;base64" in response.data


def test_generate_post_empty_data_shows_error(client):
    response = client.post("/generate", data={"kind": "text", "data": ""})
    assert response.status_code == 200
    assert b"Enter some text" in response.data
    assert b"data:image/png;base64" not in response.data


def test_generate_post_with_logo(client):
    logo = io.BytesIO()
    Image.new("RGB", (80, 80), "#B03A2E").save(logo, format="PNG")
    response = client.post(
        "/generate",
        data={
            "kind": "text", "data": "https://example.com",
            "error_correction": "H",
            "logo": (io.BytesIO(logo.getvalue()), "logo.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"data:image/png;base64" in response.data


def test_generate_post_bad_logo_shows_error(client):
    response = client.post(
        "/generate",
        data={
            "kind": "text", "data": "https://example.com",
            "logo": (io.BytesIO(b"not an image"), "logo.png"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"not a readable image" in response.data


def test_read_get(client):
    assert client.get("/read").status_code == 200


def test_read_post_decodes(client):
    response = client.post(
        "/read",
        data={"image": (io.BytesIO(_qr_bytes()), "code.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"https://example.com" in response.data


def test_read_post_verify_pass_and_fail(client):
    good = client.post(
        "/read",
        data={
            "image": (io.BytesIO(_qr_bytes()), "code.png"),
            "expected": "https://example.com",
        },
        content_type="multipart/form-data",
    )
    assert b"PASS" in good.data
    bad = client.post(
        "/read",
        data={
            "image": (io.BytesIO(_qr_bytes()), "code.png"),
            "expected": "https://other.com",
        },
        content_type="multipart/form-data",
    )
    assert b"FAIL" in bad.data


def test_read_post_blank_image(client):
    blank = io.BytesIO()
    Image.new("RGB", (200, 200), "white").save(blank, format="PNG")
    response = client.post(
        "/read",
        data={"image": (io.BytesIO(blank.getvalue()), "blank.png")},
        content_type="multipart/form-data",
    )
    assert b"No QR code could be decoded" in response.data


def test_redirect_logs_scan_and_redirects(client):
    record = create_record("https://example.com/menu")
    response = client.get(
        f"/r/{record['id']}", headers={"User-Agent": "WebTest/1.0"}
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/menu"
    scans = read_scans()
    assert len(scans) == 1
    assert scans[0]["code_id"] == record["id"]
    assert scans[0]["source"] == "redirect"
    assert scans[0]["user_agent"] == "WebTest/1.0"


def test_redirect_missing_is_404_and_expired_is_410(client):
    assert client.get("/r/zzzzzz").status_code == 404
    record = create_record("https://example.com/old", expires="2020-01-01")
    response = client.get(f"/r/{record['id']}")
    assert response.status_code == 410
    assert b"expired" in response.data.lower()


def test_dynamic_page_create_list_retarget_delete(client):
    assert client.get("/dynamic").status_code == 200
    created = client.post(
        "/dynamic",
        data={"action": "create", "target": "https://example.com/menu",
              "name": "Menu"},
    )
    assert created.status_code == 200
    assert b"Created dynamic QR" in created.data
    record = list_records()[0]
    assert resolve_record(record["id"]) == ("ok", "https://example.com/menu")
    listed = client.get("/dynamic")
    assert b"data:image/png;base64" in listed.data
    client.post(
        "/dynamic",
        data={"action": "retarget", "id": record["id"],
              "new_target": "https://example.com/new-menu"},
    )
    assert resolve_record(record["id"]) == ("ok", "https://example.com/new-menu")
    client.post("/dynamic", data={"action": "delete", "id": record["id"]})
    assert list_records() == []


def test_dynamic_page_bad_target_shows_error(client):
    response = client.post(
        "/dynamic", data={"action": "create", "target": "ftp://example.com/x"}
    )
    assert response.status_code == 200
    assert b"http://" in response.data
    assert list_records() == []


def test_batch_page_csv_returns_zip(client):
    assert client.get("/batch").status_code == 200
    csv_data = b"data,type,output\nhttps://example.com,text,site.png\n"
    response = client.post(
        "/batch",
        data={"file": (io.BytesIO(csv_data), "codes.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert response.content_type == "application/zip"
    assert zipfile.ZipFile(io.BytesIO(response.data)).namelist() == ["site.png"]


def test_batch_page_bad_file_shows_error(client):
    response = client.post(
        "/batch",
        data={"file": (io.BytesIO(b"hello"), "x.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b".csv or .json" in response.data


def test_gallery_page(client):
    response = client.get("/gallery")
    assert response.status_code == 200
    assert response.data.count(b"data:image/png;base64") == 4
    assert b"Mugazi Kitchen menu" in response.data
    assert b"TICZEN store" in response.data
