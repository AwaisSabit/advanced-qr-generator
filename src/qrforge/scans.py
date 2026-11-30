"""Scan log: a local record of every time a QR code is scanned.

Each scan is one JSON line in ``~/.qrforge/scans.jsonl``
(``QRFORGE_HOME`` overrides it): when it happened, which code
was scanned, where the scan came from (a web redirect, a
``qrforge read --log`` or the web app) and the user agent when
one is available. The log lives outside the project and is never
committed to git — it is usage data, not source code.

The log is append-only. A malformed line is skipped when the
log is read, so one bad write never breaks the report.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from qrforge.dynamic import qrforge_home


def code_id_from_text(text: str) -> str:
    """Turn decoded text into a scan-log code ID.

    A dynamic QR's redirect URL (``.../r/<id>``) is shortened to
    just the ID, so scans of the same printed code group together
    in the report whether they came from a redirect or a read.
    Any other text is used as-is.
    """
    match = re.search(r"/r/([A-Za-z0-9]{6})$", text.strip())
    return match.group(1) if match else text


def scans_path(home: str | Path | None = None) -> Path:
    """Return the scan log file path."""
    return (Path(home) if home else qrforge_home()) / "scans.jsonl"


def log_scan(
    code_id: str,
    source: str,
    user_agent: str | None = None,
    home: str | Path | None = None,
) -> dict:
    """Append one scan record and return it.

    ``code_id`` is the dynamic QR's short ID, or the decoded text
    for a plain ``read``. ``source`` is ``redirect``, ``read`` or
    ``web``.
    """
    if not code_id or not str(code_id).strip():
        raise ValueError("A scan needs a code ID.")
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code_id": str(code_id),
        "source": source,
        "user_agent": user_agent or None,
    }
    path = scans_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record


def read_scans(home: str | Path | None = None) -> list[dict]:
    """Read all scan records, oldest first.

    Malformed lines are skipped, so one bad write never breaks
    the report.
    """
    path = scans_path(home)
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and "code_id" in record and "time" in record:
            records.append(record)
    return records


def scan_report(days: int | None = None, home: str | Path | None = None) -> dict:
    """Summarise the scan log.

    Returns ``{"total": n, "by_code": {id: count}, "by_day":
    {date: count}, "most_scanned": (id, count) or None}``.
    ``days`` limits the report to scans from the last N days.
    """
    from collections import Counter

    records = read_scans(home)
    if days is not None:
        cutoff = datetime.now(timezone.utc).date()
        kept = []
        for record in records:
            try:
                day = datetime.fromisoformat(record["time"]).date()
            except ValueError:
                continue
            if (cutoff - day).days < days:
                kept.append(record)
        records = kept
    by_code = Counter(record["code_id"] for record in records)
    by_day = Counter(record["time"][:10] for record in records)
    most = by_code.most_common(1)
    return {
        "total": len(records),
        "by_code": dict(by_code.most_common()),
        "by_day": dict(sorted(by_day.items())),
        "most_scanned": most[0] if most else None,
    }
