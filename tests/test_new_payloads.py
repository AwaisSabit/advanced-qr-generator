"""Tests for the v2 payloads: geo, calendar, WhatsApp and payments."""

from datetime import datetime

import pytest

from qrforge.payloads import (
    calendar_payload,
    geo_payload,
    payment_link_payload,
    upi_payload,
    whatsapp_payload,
)


def test_geo_payload_plain():
    assert geo_payload(31.5204, 74.3587) == "geo:31.5204,74.3587"


def test_geo_payload_with_query():
    assert geo_payload(31.5204, 74.3587, "Lahore") == "geo:31.5204,74.3587?q=Lahore"


def test_geo_payload_rejects_bad_coordinates():
    with pytest.raises(ValueError, match="Latitude"):
        geo_payload(91, 74.3587)
    with pytest.raises(ValueError, match="Longitude"):
        geo_payload(31.5204, 181)
    with pytest.raises(ValueError, match="numbers"):
        geo_payload("north", "east")


def test_calendar_payload_full():
    payload = calendar_payload(
        "Family dinner", "20261225T190000", "20261225T210000",
        location="Lahore", description="Bring dessert",
    )
    assert "BEGIN:VCALENDAR" in payload
    assert "SUMMARY:Family dinner" in payload
    assert "DTSTART:20261225T190000" in payload
    assert "DTEND:20261225T210000" in payload
    assert "LOCATION:Lahore" in payload
    assert "DESCRIPTION:Bring dessert" in payload
    assert "END:VCALENDAR" in payload


def test_calendar_payload_accepts_datetimes():
    payload = calendar_payload(
        "Meeting", datetime(2026, 12, 25, 19, 0), datetime(2026, 12, 25, 20, 0)
    )
    assert "DTSTART:20261225T190000" in payload
    assert "DTEND:20261225T200000" in payload


def test_calendar_payload_rejects_end_before_start():
    with pytest.raises(ValueError, match="end after it starts"):
        calendar_payload("X", "20261225T210000", "20261225T190000")


def test_calendar_payload_rejects_bad_format():
    with pytest.raises(ValueError, match="YYYYMMDDTHHMMSS"):
        calendar_payload("X", "25 Dec 2026", "20261225T210000")


def test_calendar_payload_rejects_empty_title():
    with pytest.raises(ValueError, match="title"):
        calendar_payload("  ", "20261225T190000", "20261225T210000")


def test_whatsapp_payload_plain():
    assert whatsapp_payload("+92 300 1234567") == "https://wa.me/923001234567"


def test_whatsapp_payload_with_message():
    payload = whatsapp_payload("0300 1234567", "Hello!")
    assert payload == "https://wa.me/03001234567?text=Hello%21"


def test_whatsapp_payload_rejects_bad_number():
    with pytest.raises(ValueError, match="phone number"):
        whatsapp_payload("not a number")


def test_upi_payload_full():
    payload = upi_payload("mugazi@okhdfc", "Mugazi Kitchen", 250, "Malai Boti Pizza")
    assert payload.startswith("upi://pay?")
    assert "pa=mugazi%40okhdfc" in payload
    assert "pn=Mugazi%20Kitchen" in payload
    assert "am=250" in payload
    assert "tn=Malai%20Boti%20Pizza" in payload


def test_upi_payload_minimal():
    assert upi_payload("shop@bank") == "upi://pay?pa=shop%40bank"


def test_upi_payload_rejects_bad_id():
    with pytest.raises(ValueError, match="UPI ID"):
        upi_payload("not-an-id")


def test_upi_payload_rejects_bad_amount():
    with pytest.raises(ValueError, match="positive"):
        upi_payload("shop@bank", amount=-5)
    with pytest.raises(ValueError, match="number"):
        upi_payload("shop@bank", amount="lots")


def test_payment_link_payload_accepts_known_schemes():
    assert payment_link_payload("upi://pay?pa=shop%40bank") == "upi://pay?pa=shop%40bank"
    url = "https://example.com/pay/123"
    assert payment_link_payload(url) == url


def test_payment_link_payload_rejects_other_schemes():
    with pytest.raises(ValueError, match="upi://"):
        payment_link_payload("ftp://example.com/pay")
    with pytest.raises(ValueError, match="empty"):
        payment_link_payload("   ")
