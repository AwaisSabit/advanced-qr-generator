"""Tests for the scan log and the scans report."""

import json

import pytest

from qrforge.scans import (
    code_id_from_text,
    log_scan,
    read_scans,
    scan_report,
    scans_path,
)


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    monkeypatch.setenv("QRFORGE_HOME", str(tmp_path / "home"))


def test_log_scan_appends_a_record():
    record = log_scan("abc123", "redirect", user_agent="TestAgent/1.0")
    assert record["code_id"] == "abc123"
    assert record["source"] == "redirect"
    assert record["user_agent"] == "TestAgent/1.0"
    assert "time" in record
    assert scans_path().exists()


def test_read_scans_returns_records_in_order():
    log_scan("abc123", "redirect")
    log_scan("xyz789", "read")
    records = read_scans()
    assert [r["code_id"] for r in records] == ["abc123", "xyz789"]


def test_read_scans_skips_malformed_lines():
    path = scans_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '{"code_id": "abc123", "time": "2026-11-30T10:00:00+00:00"}\n'
        "this is not json\n"
        '{"code_id": "xyz789", "time": "2026-11-30T10:01:00+00:00"}\n',
        encoding="utf-8",
    )
    assert [r["code_id"] for r in read_scans()] == ["abc123", "xyz789"]


def test_read_scans_empty_when_no_log():
    assert read_scans() == []


def test_log_scan_rejects_empty_code_id():
    with pytest.raises(ValueError, match="code ID"):
        log_scan("   ", "read")


def test_code_id_from_text_extracts_redirect_id():
    assert code_id_from_text("http://127.0.0.1:5000/r/AbC123") == "AbC123"
    assert code_id_from_text("https://example.com") == "https://example.com"


def test_scan_report_totals():
    log_scan("abc123", "redirect")
    log_scan("abc123", "redirect")
    log_scan("xyz789", "read")
    report = scan_report()
    assert report["total"] == 3
    assert report["by_code"] == {"abc123": 2, "xyz789": 1}
    assert report["most_scanned"] == ("abc123", 2)
    assert len(report["by_day"]) == 1


def test_scan_report_empty_log():
    report = scan_report()
    assert report == {"total": 0, "by_code": {}, "by_day": {}, "most_scanned": None}


def test_scan_report_days_filter():
    path = scans_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '{"code_id": "old", "time": "2020-01-01T10:00:00+00:00", "source": "read"}\n',
        encoding="utf-8",
    )
    log_scan("fresh", "read")
    assert scan_report(days=7)["total"] == 1
    assert scan_report()["total"] == 2
