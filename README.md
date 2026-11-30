# QRForge — Advanced QR Code Generator

**Version 2.0.0** — read codes back, verify them, style them
further, make dynamic codes that can change target without
reprinting, and use the Flask web demo.

> Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

Generate QR codes in Python for text, URLs, WiFi networks, contacts
(vCard), email, phone numbers, SMS, map locations, calendar events,
WhatsApp chats and payments — with colours, gradients, module shapes,
custom finder eyes, a logo in the centre, "Scan me" frames, PNG, SVG
and terminal output, batch generation from CSV or JSON files — and
read QR codes back from image files, with self-verification that a
generated code really scans.

> Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Problem

Most QR tools only make a plain black-and-white code for a link.
Sharing WiFi, a contact card or a branded code needs the right
payload format, error correction and styling — QRForge puts all of
that in one small, tested command line tool and Python library.

## Features

- Text and URL QR codes with four error correction levels (L, M, Q, H)
- Styled codes: custom colours, gradients, rounded, square, dot, gapped
  and bar modules, and custom finder-eye shapes (square, rounded, circle)
- "Scan me" frames with a caption line under the code
- WiFi QR codes (WPA, WEP, open networks, hidden SSID)
- vCard contact QR codes
- Email, phone and SMS QR codes
- Map location (geo:) and calendar event (VCALENDAR) QR codes
- WhatsApp chat and payment (UPI and payment-link) QR codes
- Logo embedded in the centre of a code (use error correction H)
- PNG, SVG and terminal output
- Batch generation from CSV and JSON files
- Read QR codes back from image files (`read`) and verify a code
  decodes to an expected value (`verify`)
- Dynamic QR codes: short redirect IDs whose target can change
  without reprinting, with expiry dates and a local scan log
  (`dynamic`, `scans`)
- Branded templates (`mugazi`, `ticzen` and your own in
  `qrforge.toml`) with `--template`
- A Flask web demo (`qrforge web`): generate, read, dynamic QRs,
  batch and a gallery, all in the browser
- Command line interface with `generate`, `wifi`, `vcard`, `email`,
  `phone`, `sms`, `geo`, `event`, `whatsapp`, `upi`, `payment`,
  `batch`, `info`, `read`, `verify`, `dynamic`, `scans`,
  `templates` and `web` subcommands

## What's new in 2.0.0

- **Read and verify.** `qrforge read` decodes a QR code from an
  image file (OpenCV), and `qrforge verify` checks it against an
  expected value — every generated code can now prove it scans.
- **More styling.** Gradient fills (vertical, horizontal, radial,
  square), custom finder-eye shapes (rounded, circle) and
  "Scan me" caption frames.
- **More payloads.** Map locations, calendar events, WhatsApp
  chats, UPI payments and payment links.
- **Dynamic QRs.** Short redirect IDs whose target can change
  without reprinting, with expiry dates, a local scan log and a
  `qrforge scans` report.
- **Templates.** Branded presets for Mugazi Kitchen and TICZEN,
  plus your own in `qrforge.toml`.
- **Web demo.** `qrforge web` serves a browser front end with
  generate, read, dynamic QRs, batch ZIP download and a gallery
  — and it serves the dynamic redirect URLs.

## Stack

- Python 3.11+
- [qrcode](https://github.com/lincolnloop/python-qrcode) (`qrcode[pil]`)
  for all QR encoding (version 8.2)
- [Pillow](https://python-pillow.org/) for image rendering and logos
- [OpenCV](https://opencv.org/) (`opencv-python-headless`) for reading
  QR codes back from images
- [Flask](https://flask.palletsprojects.com/) for the web demo
- pytest for tests

## Install

Requires Python 3.11 or newer.

```bash
git clone https://github.com/AwaisSabit/advanced-qr-generator.git
cd advanced-qr-generator
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .[test]           # editable install, including pytest
```

## Usage

### Text and URLs

```bash
qrforge generate "https://example.com" --output website.png
qrforge generate "Hello, world!" --output hello.svg   # vector output
qrforge generate "https://example.com"                # draws in the terminal
```

### WiFi

```bash
qrforge wifi --ssid "MyHomeWiFi" --password "secret123" --output wifi.png
qrforge wifi --ssid "CoffeeShop" --security nopass --output open.png
qrforge wifi --ssid "HiddenNet" --password "secret123" --hidden --output hidden.png
```

A phone that scans the code offers to join the network. The payload
follows the standard format, for example
`WIFI:T:WPA;S:MyHomeWiFi;P:secret123;;`.

### Contacts (vCard)

```bash
qrforge vcard --name "Awais Sabit" --phone "+92 300 1234567" \
    --email "awaissabit@gmail.com" --org "Mugazi Kitchen" \
    --output contact.png
```

A phone that scans the code offers to save the contact.

### Email, phone and SMS

```bash
qrforge email awaissabit@gmail.com --subject "Hello" --body "How are you?" --output mail.png
qrforge phone "+92 300 1234567" --output call.png
qrforge sms "+92 300 1234567" --message "Hello!" --output text.png
```

### Styling, gradients, eyes and logos

```bash
qrforge generate "https://github.com/AwaisSabit" --output styled.png \
    --shape dots --fill "#1a5276" --error-correction H --logo logo.png
qrforge generate "https://example.com" --output gradient.png \
    --gradient vertical --gradient-colors "#1a5276,#2980b9"
qrforge generate "https://example.com" --output eyes.png \
    --shape rounded --eye-shape circle
qrforge generate "https://example.com" --output framed.png \
    --frame "Scan me"
```

Module shapes: `square`, `rounded`, `dots`, `gapped`, `bars`,
`bars-horizontal`. Gradients: `vertical`, `horizontal`, `radial`,
`square` — each fades between two colours given with
`--gradient-colors`. Eye shapes: `square`, `rounded`, `circle`.
Colours are names (`navy`) or hex (`#1a5276`).
Error correction: `L` (7% recovery), `M` (15%), `Q` (25%),
`H` (30%). Use `H` (or at least `Q`) with a logo, since the logo
covers the centre modules. Frames and logos are PNG features;
SVG output stays a plain vector code.

### Map locations, calendar events, WhatsApp and payments

```bash
qrforge geo --lat 31.5204 --lon 74.3587 --query "Lahore" --output place.png
qrforge event --title "Family dinner" --start 20261225T190000 \
    --end 20261225T210000 --location "Lahore" --output dinner.png
qrforge whatsapp "+92 300 1234567" --message "Hello!" --output chat.png
qrforge upi --payee-id "shop@bank" --name "Mugazi Kitchen" \
    --amount 250 --note "Malai Boti Pizza" --output pay.png
qrforge payment "https://example.com/pay/123" --output pay.png
```

### Dynamic QR codes, scan log and templates

```bash
qrforge dynamic create "https://example.com/menu" --name "Mugazi menu" \
    --output menu.png
qrforge dynamic resolve <id>
qrforge dynamic retarget <id> "https://example.com/new-menu"
qrforge dynamic list
qrforge dynamic create "https://example.com/promo" \
    --expires 2026-12-31 --output promo.png
qrforge scans
qrforge templates
qrforge generate "https://example.com" --template mugazi --output brand.png
```

A dynamic code points at a short redirect URL
(`http://127.0.0.1:5000/r/<id>`) served by the web demo, so the
target can change without reprinting the code. An expired code
resolves to an expiry notice, never to its old target. Every
redirect hit is written to the local scan log, and `qrforge
scans` reports totals per code, scans per day and the
most-scanned code. The registry and the scan log live in
`~/.qrforge/` and are never committed to git.

Templates bundle a brand's styling: `mugazi` (Mugazi Kitchen)
and `ticzen` (TICZEN) ship with QRForge, and `qrforge.toml`
(see `examples/qrforge.toml`) adds your own. A style flag given
on the command line wins over the template.

### Web demo

```bash
qrforge web
```

Then open http://127.0.0.1:5000 in a browser:

- **Generate** — text, URLs and every payload type, with colours,
  gradients, shapes, eye shapes, logo upload, frames and templates.
  The page shows a live preview and verifies the code decodes.
- **Read & verify** — upload a QR image, see what it holds, and
  check it against an expected value.
- **Dynamic QRs** — create, list, retarget and delete dynamic
  codes, with a QR preview for each.
- **Batch** — upload a CSV or JSON file and download a ZIP of
  PNG images.
- **Gallery** — example codes for the Mugazi Kitchen menu, the
  TICZEN store, guest WiFi and a contact card.

The web demo serves the dynamic redirect URLs, so a printed
dynamic code works while the demo is running. Use
`qrforge web --host 0.0.0.0 --port 5000` to reach it from
another device on the same network.

### Reading and verifying

```bash
qrforge read website.png
qrforge verify website.png "https://example.com"
```

`read` prints the text a QR image holds (or reports that no code
could be found). `verify` prints PASS when the image decodes to
the expected value and FAIL — with the text it actually holds —
when it does not. Both exit with code 1 when the code cannot be
read or does not match.

### Batch generation

One code per row, from a CSV or JSON file:

```bash
qrforge batch examples/sample.csv --output-dir generated
```

`examples/sample.csv` shows the columns: `data`, `type`, `output`,
`fill_color`, `module_shape`. Rows can also be `type=wifi` (with
`ssid`, `password`, `security`, `hidden`), `type=vcard` (with
`name`, `phone`, `email`, `org`), `type=email`, `type=phone` or
`type=sms`. A JSON file holds a list of the same row objects.
Rows without an `output` name are saved as `qr-1.png`, `qr-2.png`
and so on, and a bad row fails with its row number in the message.

### Inspect a code

```bash
qrforge info "https://example.com"
```

```text
Data: https://example.com
Data length: 19 characters
QR version: 2
Error correction: M (15% recovery)
Modules: 33 x 33
Image size: 330 x 330 px
```

### As a library

```python
from qrforge import QRConfig, save_qr
from qrforge.payloads import wifi_payload

config = QRConfig(
    wifi_payload("MyHomeWiFi", "secret123"),
    error_correction="H",
    module_shape="rounded",
    fill_color="#1a5276",
)
save_qr(config, "wifi.png")   # PNG; use a .svg path for vector output
```

### Demo

```bash
python examples/demo.py        # writes examples/output/*.png and *.svg
```

## Tests

```bash
python -m pytest -q
```

190 tests cover core generation, error correction levels, styling,
gradients, finder eyes and frames, WiFi/vCard/email/phone/SMS/
geo/calendar/WhatsApp/UPI/payment payload formats, logo embedding,
SVG and terminal output, decoding and self-verification, dynamic
QRs with retargeting and expiry, the scan log and report,
templates, batch generation, the Flask web routes and every CLI
subcommand.

## Limitations

- QR codes have a maximum data capacity that depends on the error
  correction level; very long text with level H may fail to fit
  (the `qrcode` library raises an error in that case).
- A logo in the centre covers part of the code, so use error
  correction level H (or at least Q) with a logo.
- SVG output is a single-colour vector code; styled module shapes,
  gradients, eye shapes, logos and frames are PNG features.
- This version of the `qrcode` library (8.2) has no separate
  eye-pattern (finder) drawers, so QRForge redraws the finder
  patterns itself for the rounded and circle eye shapes.
- Reading a code back needs a clear, high-contrast image.
  Verification is most reliable on standard-styled codes:
  gradients, rounded modules, logos and frames can make decoding
  fail, and `verify` reports that honestly instead of claiming
  the code scans. When in doubt, verify before printing.
- A dynamic QR code only redirects while the web demo is running
  and reachable at the base URL it was created with
  (default http://127.0.0.1:5000). The registry and scan log are
  local to one machine: moving to another machine needs the
  `~/.qrforge/` files copied over.
- The web demo is a local demo server, not a production service:
  it has no login, no rate limiting and no HTTPS of its own.

## License

MIT — see [LICENSE](LICENSE).
