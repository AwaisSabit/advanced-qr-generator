"""Tests for dynamic QR codes: registry, retargeting, expiry."""

import pytest

from qrforge.dynamic import (
    create_record,
    delete_record,
    get_record,
    is_expired,
    list_records,
    parse_expiry,
    resolve_record,
    retarget_record,
)


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    monkeypatch.setenv("QRFORGE_HOME", str(tmp_path / "home"))


def test_create_and_resolve():
    record = create_record("https://example.com/menu", name="Menu")
    assert len(record["id"]) == 6
    assert record["redirect_url"].endswith(f"/r/{record['id']}")
    assert resolve_record(record["id"]) == ("ok", "https://example.com/menu")


def test_create_rejects_non_http_target():
    with pytest.raises(ValueError, match="http://"):
        create_record("ftp://example.com/menu")


def test_create_ids_are_unique():
    ids = {create_record(f"https://example.com/{n}")["id"] for n in range(50)}
    assert len(ids) == 50


def test_retarget_changes_target_without_new_id():
    record = create_record("https://example.com/old")
    updated = retarget_record(record["id"], "https://example.com/new")
    assert updated["id"] == record["id"]
    assert updated["target"] == "https://example.com/new"
    assert resolve_record(record["id"]) == ("ok", "https://example.com/new")


def test_retarget_unknown_id_raises_key_error():
    with pytest.raises(KeyError):
        retarget_record("zzzzzz", "https://example.com/new")


def test_retarget_rejects_bad_target():
    record = create_record("https://example.com/old")
    with pytest.raises(ValueError, match="http://"):
        retarget_record(record["id"], "not-a-url")


def test_expired_record_does_not_resolve():
    record = create_record("https://example.com/old", expires="2020-01-01")
    assert is_expired(record) is True
    assert resolve_record(record["id"]) == ("expired", None)


def test_future_expiry_still_resolves():
    record = create_record("https://example.com/new", expires="2099-01-01")
    assert is_expired(record) is False
    assert resolve_record(record["id"]) == ("ok", "https://example.com/new")


def test_parse_expiry_date_means_end_of_day():
    assert parse_expiry("2026-12-31") == "2026-12-31T23:59:59"


def test_parse_expiry_rejects_garbage():
    with pytest.raises(ValueError, match="Expiry"):
        parse_expiry("next Christmas")


def test_missing_record_resolves_to_missing():
    assert resolve_record("zzzzzz") == ("missing", None)


def test_list_and_delete():
    first = create_record("https://example.com/one")
    second = create_record("https://example.com/two")
    assert [r["id"] for r in list_records()] == [first["id"], second["id"]]
    assert get_record(first["id"])["target"] == "https://example.com/one"
    assert delete_record(first["id"]) is True
    assert delete_record(first["id"]) is False
    assert [r["id"] for r in list_records()] == [second["id"]]
