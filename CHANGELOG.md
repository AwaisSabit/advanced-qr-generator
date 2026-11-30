# Changelog

## 2.0.0 — 2026-11-30

- Read QR codes back from image files (`qrforge read`, OpenCV)
  and verify a code decodes to an expected value (`qrforge verify`).
- Gradient fills (vertical, horizontal, radial, square), custom
  finder-eye shapes (rounded, circle) and "Scan me" frames.
- New payloads: map locations (geo:), calendar events (VCALENDAR),
  WhatsApp chats, UPI payments and payment links.
- Dynamic QR codes: short redirect IDs whose target can change
  without reprinting, with expiry dates, a local scan log and a
  scans report.
- Branded templates (`mugazi`, `ticzen`, plus `qrforge.toml`) with
  `--template`.
- A Flask web demo (`qrforge web`): generate, read and verify,
  dynamic QRs, batch ZIP download and an example gallery.

## 1.0.0 — 2026-11-17

- First release: text and URL QR codes, styled codes, WiFi, vCard,
  email, phone and SMS payloads, logo embedding, PNG, SVG and
  terminal output, batch generation from CSV and JSON, and a command
  line interface with `generate`, `wifi`, `vcard`, `batch` and
  `info` subcommands.
