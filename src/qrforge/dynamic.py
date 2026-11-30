"""Dynamic QR codes: a local registry of short IDs.

A normal QR code freezes its target in the printed pattern. A
dynamic QR code points at a short redirect URL
(``<base_url>/r/<id>``) served by the QRForge web app, and the
registry below maps each ID to its *current* target — so the
destination can change without reprinting the code.

The registry lives outside the project, in ``~/.qrforge/``
(``QRFORGE_HOME`` overrides it), and is a plain JSON file. It is
never committed to git: it holds live redirect state, not source
code. Each record holds its target, an optional name, its
creation time and an optional expiry.
"""

import json
import os
import secrets
import string
from datetime import datetime, timezone
from pathlib import Path

_ID_ALPHABET = string.ascii_letters + string.digits
DEFAULT_BASE_URL = "http://127.0.0.1:5000"


def qrforge_home() -> Path:
    """Return the QRForge home directory (registry and scan log)."""
    override = os.environ.get("QRFORGE_HOME")
    if override:
        return Path(override)
    return Path.home() / ".qrforge"


def registry_path(home: str | Path | None = None) -> Path:
    """Return the registry file path."""
    return (Path(home) if home else qrforge_home()) / "registry.json"


def load_registry(home: str | Path | None = None) -> dict:
    """Load the registry (``{"records": [...]}``), empty when new."""
    path = registry_path(home)
    if not path.exists():
        return {"records": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError(f"Registry file is corrupt: {path}")
    return data


def save_registry(data: dict, home: str | Path | None = None) -> Path:
    """Write the registry atomically and return its path."""
    path = registry_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)
    return path


def new_record_id(existing: set[str]) -> str:
    """Generate a short, unique record ID (6 letters/digits)."""
    while True:
        candidate = "".join(secrets.choice(_ID_ALPHABET) for _ in range(6))
        if candidate not in existing:
            return candidate


def parse_expiry(value) -> str | None:
    """Normalise an expiry to an ISO datetime string, or ``None``.

    Accepts ``YYYY-MM-DD`` (expires at the end of that day) or a
    full ISO datetime. Raises ``ValueError`` for anything else.
    """
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None).isoformat(timespec="seconds")
    text = str(value).strip()
    try:
        if len(text) == 10:
            day = datetime.strptime(text, "%Y-%m-%d")
            return day.replace(hour=23, minute=59, second=59).isoformat(timespec="seconds")
        return datetime.fromisoformat(text).replace(tzinfo=None).isoformat(timespec="seconds")
    except ValueError:
        raise ValueError(
            "Expiry must be YYYY-MM-DD or an ISO datetime, "
            f"got {value!r}."
        ) from None


def create_record(
    target: str,
    name: str | None = None,
    expires=None,
    base_url: str = DEFAULT_BASE_URL,
    home: str | Path | None = None,
) -> dict:
    """Create a dynamic QR record and save it to the registry.

    The target must be an ``http://`` or ``https://`` URL. Returns
    the record, including its short ``id`` and ``redirect_url``.
    """
    if not target or not target.strip():
        raise ValueError("A dynamic QR needs a target URL.")
    target = target.strip()
    if not (target.startswith("http://") or target.startswith("https://")):
        raise ValueError(
            f"A dynamic QR target must start with http:// or https://, got {target!r}."
        )
    data = load_registry(home)
    record_id = new_record_id({r["id"] for r in data["records"]})
    record = {
        "id": record_id,
        "target": target,
        "name": name.strip() if name else None,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "expires": parse_expiry(expires),
        "redirect_url": f"{base_url.rstrip('/')}/r/{record_id}",
    }
    data["records"].append(record)
    save_registry(data, home)
    return record


def get_record(record_id: str, home: str | Path | None = None) -> dict | None:
    """Return one record by ID, or ``None`` when it does not exist."""
    for record in load_registry(home)["records"]:
        if record["id"] == record_id:
            return record
    return None


def list_records(home: str | Path | None = None) -> list[dict]:
    """Return all records, oldest first."""
    return load_registry(home)["records"]


def retarget_record(
    record_id: str, new_target: str, home: str | Path | None = None
) -> dict:
    """Point a dynamic QR at a new target, without reprinting it.

    Returns the updated record. Raises ``KeyError`` for an unknown
    ID and ``ValueError`` for a bad target.
    """
    if not new_target or not new_target.strip():
        raise ValueError("A dynamic QR needs a target URL.")
    new_target = new_target.strip()
    if not (new_target.startswith("http://") or new_target.startswith("https://")):
        raise ValueError(
            "A dynamic QR target must start with http:// or https://, "
            f"got {new_target!r}."
        )
    data = load_registry(home)
    for record in data["records"]:
        if record["id"] == record_id:
            record["target"] = new_target
            save_registry(data, home)
            return record
    raise KeyError(f"No dynamic QR with ID {record_id!r}.")


def delete_record(record_id: str, home: str | Path | None = None) -> bool:
    """Delete a record. Returns ``True`` when one was removed."""
    data = load_registry(home)
    kept = [r for r in data["records"] if r["id"] != record_id]
    if len(kept) == len(data["records"]):
        return False
    data["records"] = kept
    save_registry(data, home)
    return True


def is_expired(record: dict, now: datetime | None = None) -> bool:
    """Return ``True`` when a record's expiry has passed."""
    if not record.get("expires"):
        return False
    current = now or datetime.now(timezone.utc).replace(tzinfo=None)
    return datetime.fromisoformat(record["expires"]) <= current


def resolve_record(
    record_id: str, home: str | Path | None = None
) -> tuple[str, str | None]:
    """Resolve a short ID to its current target.

    Returns ``("ok", target)``, ``("expired", None)`` or
    ``("missing", None)``. An expired ID never reveals its target.
    """
    record = get_record(record_id, home)
    if record is None:
        return "missing", None
    if is_expired(record):
        return "expired", None
    return "ok", record["target"]
