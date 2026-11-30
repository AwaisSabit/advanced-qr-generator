"""Tests for the dynamic, scans and templates CLI subcommands."""

import pytest

from qrforge.cli import main
from qrforge.dynamic import list_records
from qrforge.scans import read_scans


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    monkeypatch.setenv("QRFORGE_HOME", str(tmp_path / "home"))


def _create(tmp_path, capsys, url="https://example.com/menu"):
    out = tmp_path / "dyn.png"
    assert main([
        "dynamic", "create", url, "--name", "Menu",
        "--output", str(out),
    ]) == 0
    assert out.exists()
    record = list_records()[0]
    capsys.readouterr()
    return record


def test_cli_dynamic_create_and_resolve(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    assert main(["dynamic", "resolve", record["id"]]) == 0
    assert capsys.readouterr().out.strip() == "https://example.com/menu"


def test_cli_dynamic_create_qr_decodes_to_redirect(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    out = tmp_path / "dyn.png"
    assert main(["read", str(out)]) == 0
    assert capsys.readouterr().out.strip() == record["redirect_url"]


def test_cli_dynamic_retarget(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    assert main([
        "dynamic", "retarget", record["id"], "https://example.com/new-menu",
    ]) == 0
    assert "retargeted" in capsys.readouterr().out
    assert main(["dynamic", "resolve", record["id"]]) == 0
    assert capsys.readouterr().out.strip() == "https://example.com/new-menu"


def test_cli_dynamic_resolve_missing_exits_one(tmp_path, capsys):
    assert main(["dynamic", "resolve", "zzzzzz"]) == 1
    assert "No dynamic QR" in capsys.readouterr().err


def test_cli_dynamic_expired_resolve_exits_one(tmp_path, capsys):
    out = tmp_path / "old.png"
    assert main([
        "dynamic", "create", "https://example.com/old",
        "--expires", "2020-01-01", "--output", str(out),
    ]) == 0
    record = list_records()[0]
    assert main(["dynamic", "resolve", record["id"]]) == 1
    assert "expired" in capsys.readouterr().err


def test_cli_dynamic_list_shows_status(tmp_path, capsys):
    _create(tmp_path, capsys)
    assert main(["dynamic", "list"]) == 0
    out = capsys.readouterr().out
    assert "active" in out
    assert "https://example.com/menu" in out


def test_cli_dynamic_delete(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    assert main(["dynamic", "delete", record["id"]]) == 0
    assert list_records() == []
    assert main(["dynamic", "delete", record["id"]]) == 1


def test_cli_read_with_log_records_scan(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    out = tmp_path / "dyn.png"
    assert main(["read", str(out), "--log"]) == 0
    scans = read_scans()
    assert len(scans) == 1
    assert scans[0]["code_id"] == record["id"]
    assert scans[0]["source"] == "read"


def test_cli_scans_report(tmp_path, capsys):
    record = _create(tmp_path, capsys)
    out = tmp_path / "dyn.png"
    assert main(["read", str(out), "--log"]) == 0
    assert main(["read", str(out), "--log"]) == 0
    assert main(["scans"]) == 0
    text = capsys.readouterr().out
    assert "Total scans: 2" in text
    assert f"Most scanned: {record['id']} (2 scans)" in text


def test_cli_scans_empty(tmp_path, capsys):
    assert main(["scans"]) == 0
    assert "No scans recorded yet." in capsys.readouterr().out


def test_cli_templates_lists_builtins(tmp_path, capsys):
    assert main(["templates"]) == 0
    out = capsys.readouterr().out
    assert "mugazi" in out
    assert "ticzen" in out


def test_cli_template_generate(tmp_path):
    out = tmp_path / "brand.png"
    assert main([
        "generate", "https://example.com", "--template", "mugazi",
        "--output", str(out),
    ]) == 0
    assert out.exists()


def test_cli_unknown_template_exits_two(tmp_path):
    assert main([
        "generate", "https://example.com", "--template", "nope",
        "--output", str(tmp_path / "x.png"),
    ]) == 2
