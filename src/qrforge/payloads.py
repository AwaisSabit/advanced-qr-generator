"""Payload builders: the exact text a QR code must hold so phones
understand it as WiFi credentials, a contact, an email, a phone
number or an SMS.

Each builder returns a plain string; :mod:`qrforge.generator`
encodes it like any other text. Keeping the formats here means the
CLI, the batch runner and library users all produce identical
payloads, and the formats are covered by tests.
"""

from urllib.parse import quote as _url_quote


SECURITY_TYPES = ("WPA", "WEP", "nopass")


def _vcard_name_parts(full_name: str) -> tuple[str, str]:
    """Split ``"First Last"`` into ``(first, last)`` for the ``N:`` field.

    A single word is treated as the family name. Middle names stay
    with the first name.
    """
    words = full_name.split()
    if len(words) == 1:
        return "", words[0]
    return " ".join(words[:-1]), words[-1]


def vcard_payload(
    name: str,
    phone: str | None = None,
    email: str | None = None,
    org: str | None = None,
    title: str | None = None,
    url: str | None = None,
    address: str | None = None,
    note: str | None = None,
) -> str:
    """Build a vCard 3.0 payload for a contact QR code.

    Phones that scan it offer to save the contact. ``name`` is
    required, plus at least one of ``phone`` or ``email`` so the
    card is useful. Lines use CRLF, as the vCard format specifies.
    """
    if not name or not name.strip():
        raise ValueError("A vCard needs a name.")
    if not phone and not email:
        raise ValueError("A vCard needs at least a phone number or an email address.")

    first, last = _vcard_name_parts(name.strip())
    lines = ["BEGIN:VCARD", "VERSION:3.0", f"N:{last};{first};;;", f"FN:{name.strip()}"]
    if org:
        lines.append(f"ORG:{org}")
    if title:
        lines.append(f"TITLE:{title}")
    if phone:
        lines.append(f"TEL;TYPE=CELL:{phone}")
    if email:
        lines.append(f"EMAIL:{email}")
    if url:
        lines.append(f"URL:{url}")
    if address:
        lines.append(f"ADR:;;{address};;;;")
    if note:
        lines.append(f"NOTE:{note.replace(chr(10), ' ')}")
    lines.append("END:VCARD")
    return "\r\n".join(lines)


def _escape(value: str) -> str:
    """Escape the characters that are special in WiFi payloads.

    Backslash first, then semicolon, comma, colon and double quote.
    """
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace(":", "\\:")
        .replace('"', '\\"')
    )


def wifi_payload(
    ssid: str,
    password: str | None = None,
    security: str = "WPA",
    hidden: bool = False,
) -> str:
    """Build a WiFi payload, e.g. ``WIFI:T:WPA;S:Home;P:secret;;``.

    Phones that scan it offer to join the network. ``security`` is
    ``WPA`` (also covers WPA2/WPA3), ``WEP`` or ``nopass`` for an
    open network. ``hidden`` marks a network that does not broadcast
    its name. An open network must not carry a password, and a
    secured network must carry one.
    """
    if not ssid:
        raise ValueError("WiFi network name (SSID) must not be empty.")
    security = security.upper() if security.lower() != "nopass" else "nopass"
    if security not in SECURITY_TYPES:
        raise ValueError(
            f"WiFi security must be one of WPA, WEP or nopass, got {security!r}."
        )
    if security == "nopass" and password:
        raise ValueError("An open (nopass) network must not have a password.")
    if security in ("WPA", "WEP") and not password:
        raise ValueError(f"A {security} network needs a password.")

    parts = [f"WIFI:T:{security}", f"S:{_escape(ssid)}"]
    if password:
        parts.append(f"P:{_escape(password)}")
    if hidden:
        parts.append("H:true")
    return ";".join(parts) + ";;"


def email_payload(
    address: str, subject: str | None = None, body: str | None = None
) -> str:
    """Build a ``mailto:`` payload, e.g. ``mailto:a@b.com?subject=Hi``.

    Phones that scan it open a new email to ``address``. The
    subject and body are URL-encoded so spaces and punctuation
    survive the scan.
    """
    if not address or "@" not in address:
        raise ValueError(f"Not a valid email address: {address!r}.")
    parts = []
    if subject:
        parts.append(f"subject={_url_quote(subject)}")
    if body:
        parts.append(f"body={_url_quote(body)}")
    payload = f"mailto:{address.strip()}"
    if parts:
        payload += "?" + "&".join(parts)
    return payload


def phone_payload(number: str) -> str:
    """Build a ``tel:`` payload, e.g. ``tel:+923001234567``.

    Phones that scan it offer to call the number. Spaces, dashes
    and brackets are stripped, since they are not part of a
    telephone URI.
    """
    if not number or not number.strip():
        raise ValueError("A phone number must not be empty.")
    cleaned = (
        number.strip()
        .replace(" ", "")
        .replace("-", "")
        .replace("(", "")
        .replace(")", "")
    )
    if not cleaned.lstrip("+").isdigit():
        raise ValueError(f"Not a valid phone number: {number!r}.")
    return f"tel:{cleaned}"


def sms_payload(number: str, message: str | None = None) -> str:
    """Build an ``sms:`` payload, e.g. ``sms:+923001234567?body=Hi``.

    Phones that scan it open a new text message to ``number`` with
    the message already filled in when one is given.
    """
    if not number or not number.strip():
        raise ValueError("An SMS needs a phone number.")
    cleaned = (
        number.strip()
        .replace(" ", "")
        .replace("-", "")
        .replace("(", "")
        .replace(")", "")
    )
    if not cleaned.lstrip("+").isdigit():
        raise ValueError(f"Not a valid phone number: {number!r}.")
    payload = f"sms:{cleaned}"
    if message:
        payload += f"?body={_url_quote(message)}"
    return payload


def geo_payload(latitude, longitude, query: str | None = None) -> str:
    """Build a ``geo:`` payload, e.g. ``geo:31.5204,74.3587``.

    Phones that scan it open the location in a maps app.
    Latitude must be between -90 and 90, longitude between -180
    and 180. An optional ``query`` (a place name) is added as
    ``?q=``.
    """
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        raise ValueError(
            f"Latitude and longitude must be numbers, got {latitude!r}, {longitude!r}."
        ) from None
    if not -90 <= lat <= 90:
        raise ValueError(f"Latitude must be between -90 and 90, got {lat}.")
    if not -180 <= lon <= 180:
        raise ValueError(f"Longitude must be between -180 and 180, got {lon}.")
    payload = f"geo:{lat},{lon}"
    if query:
        payload += f"?q={_url_quote(query)}"
    return payload


def _ical_datetime(value) -> str:
    """Normalise a start/end value to ``YYYYMMDDTHHMMSS``.

    Accepts a ``datetime`` (naive, taken as local time) or a string
    already in that shape, with an optional trailing ``Z``.
    """
    from datetime import datetime

    if isinstance(value, datetime):
        return value.strftime("%Y%m%dT%H%M%S")
    text = str(value).strip()
    if len(text) == 15 and text[8] == "T" and text[:8].isdigit() and text[9:].isdigit():
        return text
    if len(text) == 16 and text.endswith("Z") and text[8] == "T" and text[:8].isdigit() and text[9:15].isdigit():
        return text
    raise ValueError(
        "Start and end must be datetimes or 'YYYYMMDDTHHMMSS' strings, "
        f"got {value!r}."
    )


def _ical_escape(text: str) -> str:
    """Escape commas, semicolons and newlines for iCalendar text."""
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def calendar_payload(
    title: str,
    start,
    end,
    location: str | None = None,
    description: str | None = None,
) -> str:
    """Build a VCALENDAR payload for a calendar-event QR code.

    Phones that scan it offer to add the event. ``start`` and
    ``end`` are datetimes or ``YYYYMMDDTHHMMSS`` strings, and the
    end must be after the start.
    """
    if not title or not title.strip():
        raise ValueError("A calendar event needs a title.")
    start_text = _ical_datetime(start)
    end_text = _ical_datetime(end)
    if end_text <= start_text:
        raise ValueError("A calendar event must end after it starts.")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "BEGIN:VEVENT",
        f"SUMMARY:{_ical_escape(title.strip())}",
        f"DTSTART:{start_text}",
        f"DTEND:{end_text}",
    ]
    if location:
        lines.append(f"LOCATION:{_ical_escape(location.strip())}")
    if description:
        lines.append(f"DESCRIPTION:{_ical_escape(description.strip())}")
    lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


def _clean_number(number: str, label: str) -> str:
    """Strip spaces, dashes and brackets from a phone number and
    check it is digits (with an optional leading ``+``)."""
    if not number or not number.strip():
        raise ValueError(f"A {label} needs a phone number.")
    cleaned = (
        number.strip()
        .replace(" ", "")
        .replace("-", "")
        .replace("(", "")
        .replace(")", "")
    )
    if not cleaned.lstrip("+").isdigit():
        raise ValueError(f"Not a valid phone number: {number!r}.")
    return cleaned


def whatsapp_payload(number: str, message: str | None = None) -> str:
    """Build a WhatsApp deep link, e.g. ``https://wa.me/923001234567``.

    Phones that scan it open a WhatsApp chat with ``number`` (with
    the message pre-filled when one is given). The number is kept
    in international format without the ``+``.
    """
    cleaned = _clean_number(number, "WhatsApp link").lstrip("+")
    payload = f"https://wa.me/{cleaned}"
    if message:
        payload += f"?text={_url_quote(message)}"
    return payload


def upi_payload(
    payee_id: str,
    payee_name: str | None = None,
    amount=None,
    note: str | None = None,
) -> str:
    """Build a UPI payment link, e.g. ``upi://pay?pa=shop@bank``.

    Phones that scan it open a payment app with the payee (and
    amount, when given) already filled in. ``payee_id`` must look
    like a UPI ID (``name@bank``). ``amount`` must be a positive
    number when given.
    """
    if not payee_id or "@" not in payee_id:
        raise ValueError(
            f"Not a valid UPI ID (expected name@bank): {payee_id!r}."
        )
    parts = [f"pa={_url_quote(payee_id.strip())}"]
    if payee_name:
        parts.append(f"pn={_url_quote(payee_name.strip())}")
    if amount is not None:
        try:
            value = float(amount)
        except (TypeError, ValueError):
            raise ValueError(f"Payment amount must be a number, got {amount!r}.") from None
        if value <= 0:
            raise ValueError(f"Payment amount must be positive, got {amount!r}.")
        parts.append(f"am={value:g}")
    if note:
        parts.append(f"tn={_url_quote(note)}")
    return "upi://pay?" + "&".join(parts)


def payment_link_payload(url: str) -> str:
    """Validate a generic payment link and return it unchanged.

    Accepts ``upi://`` links and ``http://``/``https://`` payment
    pages (JazzCash, Easypaisa, Stripe and similar). Anything
    else is rejected so a mistyped link fails fast.
    """
    if not url or not url.strip():
        raise ValueError("A payment link must not be empty.")
    text = url.strip()
    if not (
        text.startswith("upi://")
        or text.startswith("http://")
        or text.startswith("https://")
    ):
        raise ValueError(
            "A payment link must start with upi://, http:// or https://, "
            f"got {text!r}."
        )
    return text
