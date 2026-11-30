"""Command line interface for QRForge.

Subcommands
-----------
``generate``  a QR code for text or a URL
``wifi``      a WiFi network code
``vcard``     a contact (vCard) code
``email``     an email code (``mailto:``)
``phone``     a phone-call code (``tel:``)
``sms``       a text-message code (``sms:``)
``batch``     many codes at once from a CSV or JSON file
``info``      facts about the code a piece of data would produce
``read``      decode a QR code from an image file
``verify``    check a QR image decodes to an expected value

Every code subcommand takes the same styling options: error
correction level, colours, module shape, logo, box size and
border. The output format follows the output file suffix
(``.svg`` for vector, anything else for PNG); with no ``--output``
the code is drawn in the terminal instead.
"""

import argparse
import sys

from qrforge import __version__
from qrforge.batch import run_batch
from qrforge.decode import decode_qr_image, decode_qr_image_multi
from qrforge.dynamic import (
    DEFAULT_BASE_URL,
    create_record,
    get_record,
    is_expired,
    list_records,
    resolve_record,
    retarget_record,
)
from qrforge.generator import describe_qr, render_terminal, save_qr
from qrforge.scans import code_id_from_text, log_scan, scan_report
from qrforge.verify import verify_qr_image
from qrforge.models import QRConfig
from qrforge.payloads import (
    calendar_payload,
    email_payload,
    geo_payload,
    payment_link_payload,
    phone_payload,
    sms_payload,
    upi_payload,
    vcard_payload,
    whatsapp_payload,
    wifi_payload,
)
from qrforge.styles import MODULE_DRAWERS


def _add_style_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--error-correction",
        default="M",
        choices=["L", "M", "Q", "H"],
        help="error correction level: L (7%%), M (15%%), Q (25%%) or H (30%%) (default: M)",
    )
    parser.add_argument("--box-size", type=int, default=10,
                        help="pixel size of one module (default: 10)")
    parser.add_argument("--border", type=int, default=4,
                        help="quiet-zone width in modules (default: 4)")
    parser.add_argument("--fill", default="black",
                        help="module colour, name or #rrggbb (default: black)")
    parser.add_argument("--back", default="white",
                        help="background colour, name or #rrggbb (default: white)")
    parser.add_argument("--shape", default="square", choices=sorted(MODULE_DRAWERS),
                        help="module shape (default: square)")
    parser.add_argument("--logo", default=None,
                        help="image file to embed in the centre of the code")
    parser.add_argument("--logo-scale", type=float, default=0.2,
                        help="logo width as a fraction of the code width, up to 0.3 (default: 0.2)")
    parser.add_argument("--gradient", default=None,
                        choices=["vertical", "horizontal", "radial", "square"],
                        help="fade the modules between two colours")
    parser.add_argument("--gradient-colors", default=None,
                        help="two colours for a gradient, e.g. '#1a5276,#2980b9'")
    parser.add_argument("--eye-shape", default="square",
                        choices=["square", "rounded", "circle"],
                        help="finder (eye) pattern shape (default: square)")
    parser.add_argument("--frame", default=None,
                        help="caption line under the code, e.g. 'Scan me' (PNG only)")
    parser.add_argument("--template", default=None,
                        help="named style preset, e.g. mugazi or ticzen")
    parser.add_argument("--output", "-o", default=None,
                        help="file to write (.svg for vector, otherwise PNG)")


def _gradient_colors(args) -> tuple[str, str] | None:
    if not args.gradient_colors:
        return None
    if isinstance(args.gradient_colors, (list, tuple)):
        parts = [str(part).strip() for part in args.gradient_colors]
    else:
        parts = [part.strip() for part in args.gradient_colors.split(",")]
    if len(parts) != 2 or not all(parts):
        raise ValueError(
            "--gradient-colors needs two colours, e.g. '#1a5276,#2980b9'."
        )
    return (parts[0], parts[1])


def _config_from_args(args, data: str) -> QRConfig:
    return QRConfig(
        data,
        error_correction=args.error_correction,
        box_size=args.box_size,
        border=args.border,
        fill_color=args.fill,
        back_color=args.back,
        module_shape=args.shape,
        logo_path=args.logo,
        logo_scale=args.logo_scale,
        gradient=args.gradient,
        gradient_colors=_gradient_colors(args),
        eye_shape=args.eye_shape,
        frame_text=args.frame,
    )


def _emit(args, data: str) -> int:
    """Save the code to ``--output`` or draw it in the terminal."""
    config = _config_from_args(args, data)
    if args.output:
        path = save_qr(config, args.output)
        print(f"Saved QR code to {path}")
    else:
        print(render_terminal(config))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qrforge", description="Advanced QR code generator."
    )
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="QR code for text or a URL.")
    gen.add_argument("data", help="text or URL to encode")
    _add_style_args(gen)

    wifi = sub.add_parser("wifi", help="QR code for a WiFi network.")
    wifi.add_argument("--ssid", required=True, help="network name")
    wifi.add_argument("--password", default=None, help="network password")
    wifi.add_argument("--security", default="WPA",
                      choices=["WPA", "WEP", "nopass"],
                      help="security type (default: WPA)")
    wifi.add_argument("--hidden", action="store_true",
                      help="the network does not broadcast its name")
    _add_style_args(wifi)

    card = sub.add_parser("vcard", help="QR code for a contact (vCard).")
    card.add_argument("--name", required=True, help="full name, e.g. 'Awais Sabit'")
    card.add_argument("--phone", default=None)
    card.add_argument("--email", default=None)
    card.add_argument("--org", default=None, help="organisation")
    card.add_argument("--title", default=None, help="job title")
    card.add_argument("--url", default=None)
    card.add_argument("--address", default=None)
    card.add_argument("--note", default=None)
    _add_style_args(card)

    mail = sub.add_parser("email", help="QR code that opens a new email.")
    mail.add_argument("address", help="email address")
    mail.add_argument("--subject", default=None)
    mail.add_argument("--body", default=None)
    _add_style_args(mail)

    phone = sub.add_parser("phone", help="QR code that dials a number.")
    phone.add_argument("number", help="phone number")
    _add_style_args(phone)

    sms = sub.add_parser("sms", help="QR code that opens a text message.")
    sms.add_argument("number", help="phone number")
    sms.add_argument("--message", default=None)
    _add_style_args(sms)

    geo = sub.add_parser("geo", help="QR code for a map location.")
    geo.add_argument("--lat", required=True, help="latitude, e.g. 31.5204")
    geo.add_argument("--lon", required=True, help="longitude, e.g. 74.3587")
    geo.add_argument("--query", default=None, help="place name to show")
    _add_style_args(geo)

    event = sub.add_parser("event", help="QR code for a calendar event.")
    event.add_argument("--title", required=True, help="event title")
    event.add_argument("--start", required=True,
                       help="start, e.g. 20261225T190000")
    event.add_argument("--end", required=True,
                       help="end, e.g. 20261225T210000")
    event.add_argument("--location", default=None)
    event.add_argument("--description", default=None)
    _add_style_args(event)

    chat = sub.add_parser("whatsapp", help="QR code that opens a WhatsApp chat.")
    chat.add_argument("number", help="phone number in international format")
    chat.add_argument("--message", default=None, help="pre-filled message")
    _add_style_args(chat)

    upi = sub.add_parser("upi", help="QR code for a UPI payment.")
    upi.add_argument("--payee-id", required=True, help="UPI ID, e.g. shop@bank")
    upi.add_argument("--name", default=None, help="payee name")
    upi.add_argument("--amount", default=None, help="amount to request")
    upi.add_argument("--note", default=None, help="payment note")
    _add_style_args(upi)

    pay = sub.add_parser("payment", help="QR code for a payment link.")
    pay.add_argument("url", help="upi:// link or http(s) payment page URL")
    _add_style_args(pay)

    batch = sub.add_parser("batch", help="QR codes from a CSV or JSON file.")
    batch.add_argument("input", help="CSV or JSON file with one code per row")
    batch.add_argument("--output-dir", default="generated",
                       help="directory for the codes (default: generated)")

    info = sub.add_parser("info", help="Facts about a QR code for some data.")
    info.add_argument("data", help="text or URL to inspect")
    info.add_argument("--error-correction", default="M", choices=["L", "M", "Q", "H"])

    read = sub.add_parser("read", help="Decode a QR code from an image file.")
    read.add_argument("image", help="PNG or JPG file holding a QR code")
    read.add_argument("--multiple", action="store_true",
                      help="decode every QR code in the image, one per line")
    read.add_argument("--log", action="store_true",
                      help="record each decoded code in the local scan log")

    verify = sub.add_parser(
        "verify", help="Check a QR image decodes to an expected value.")
    verify.add_argument("image", help="PNG or JPG file holding a QR code")
    verify.add_argument("expected", help="the text the code should hold")

    dynamic = sub.add_parser(
        "dynamic", help="Dynamic QR codes with changeable targets.")
    dyn_sub = dynamic.add_subparsers(dest="dynamic_command", required=True)
    create = dyn_sub.add_parser(
        "create", help="Create a dynamic QR code.")
    create.add_argument("url", help="the target URL the code points at for now")
    create.add_argument("--name", default=None, help="a name for this code")
    create.add_argument("--expires", default=None,
                        help="expiry date, YYYY-MM-DD")
    create.add_argument("--base-url", default=DEFAULT_BASE_URL,
                        help="base URL of the redirect service "
                             "(default: http://127.0.0.1:5000)")
    _add_style_args(create)

    resolve = dyn_sub.add_parser(
        "resolve", help="Show the current target of a dynamic QR code.")
    resolve.add_argument("id", help="the short ID of the dynamic QR code")

    retarget = dyn_sub.add_parser(
        "retarget", help="Point a dynamic QR code at a new target.")
    retarget.add_argument("id", help="the short ID of the dynamic QR code")
    retarget.add_argument("url", help="the new target URL")

    listing = dyn_sub.add_parser(
        "list", help="List dynamic QR codes with their status.")
    delete = dyn_sub.add_parser(
        "delete", help="Delete a dynamic QR code.")
    delete.add_argument("id", help="the short ID of the dynamic QR code")

    scans = sub.add_parser("scans", help="Report on QR code scans.")
    scans.add_argument("--days", type=int, default=None,
                       help="only count scans from the last N days")

    templates = sub.add_parser(
        "templates", help="List the available style templates.")

    web = sub.add_parser("web", help="Run the QRForge web demo.")
    web.add_argument("--host", default="127.0.0.1",
                     help="host to listen on (default: 127.0.0.1)")
    web.add_argument("--port", type=int, default=5000,
                     help="port to listen on (default: 5000)")
    return parser


def main(argv=None) -> int:
    """Entry point for the ``qrforge`` command. Returns an exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if getattr(args, "template", None):
            from qrforge.templates import apply_template_to_args, get_template

            apply_template_to_args(args, get_template(args.template))
        if args.command == "generate":
            return _emit(args, args.data)
        if args.command == "wifi":
            return _emit(
                args,
                wifi_payload(args.ssid, args.password, args.security, args.hidden),
            )
        if args.command == "vcard":
            return _emit(
                args,
                vcard_payload(
                    args.name, args.phone, args.email, args.org,
                    args.title, args.url, args.address, args.note,
                ),
            )
        if args.command == "email":
            return _emit(args, email_payload(args.address, args.subject, args.body))
        if args.command == "phone":
            return _emit(args, phone_payload(args.number))
        if args.command == "sms":
            return _emit(args, sms_payload(args.number, args.message))
        if args.command == "geo":
            return _emit(args, geo_payload(args.lat, args.lon, args.query))
        if args.command == "event":
            return _emit(
                args,
                calendar_payload(
                    args.title, args.start, args.end,
                    args.location, args.description,
                ),
            )
        if args.command == "whatsapp":
            return _emit(args, whatsapp_payload(args.number, args.message))
        if args.command == "upi":
            return _emit(
                args,
                upi_payload(args.payee_id, args.name, args.amount, args.note),
            )
        if args.command == "payment":
            return _emit(args, payment_link_payload(args.url))
        if args.command == "batch":
            written = run_batch(args.input, args.output_dir)
            for path in written:
                print(f"Saved QR code to {path}")
            print(f"Generated {len(written)} QR code(s) in {args.output_dir}")
            return 0
        if args.command == "read":
            if args.multiple:
                found = decode_qr_image_multi(args.image)
                if not found:
                    print(f"No QR code found in {args.image}", file=sys.stderr)
                    return 1
                for text in found:
                    print(text)
                    if args.log:
                        log_scan(code_id_from_text(text), "read")
                return 0
            text = decode_qr_image(args.image)
            if text is None:
                print(f"No QR code found in {args.image}", file=sys.stderr)
                return 1
            print(text)
            if args.log:
                log_scan(code_id_from_text(text), "read")
            return 0
        if args.command == "verify":
            passed, decoded = verify_qr_image(args.image, args.expected)
            if passed:
                print(f"PASS: {args.image} decodes to the expected value.")
                return 0
            if decoded is None:
                print(f"FAIL: no QR code could be decoded from {args.image}.",
                      file=sys.stderr)
            else:
                print(f"FAIL: {args.image} decodes to {decoded!r}, "
                      f"not {args.expected!r}.", file=sys.stderr)
            return 1
        if args.command == "dynamic":
            if args.dynamic_command == "create":
                record = create_record(
                    args.url, name=args.name, expires=args.expires,
                    base_url=args.base_url,
                )
                config = _config_from_args(args, record["redirect_url"])
                print(f"Dynamic QR {record['id']} created.")
                print(f"Redirect URL: {record['redirect_url']}")
                print(f"Target: {record['target']}")
                if record["expires"]:
                    print(f"Expires: {record['expires']}")
                if args.output:
                    path = save_qr(config, args.output)
                    print(f"Saved QR code to {path}")
                else:
                    print(render_terminal(config))
                return 0
            if args.dynamic_command == "resolve":
                status, target = resolve_record(args.id)
                if status == "ok":
                    print(target)
                    return 0
                if status == "expired":
                    record = get_record(args.id)
                    when = record["expires"] if record else "unknown"
                    print(f"Dynamic QR {args.id} expired on {when}. "
                          "It no longer resolves to its target.",
                          file=sys.stderr)
                else:
                    print(f"No dynamic QR with ID {args.id!r}.",
                          file=sys.stderr)
                return 1
            if args.dynamic_command == "retarget":
                old = get_record(args.id)
                if old is None:
                    print(f"No dynamic QR with ID {args.id!r}.",
                          file=sys.stderr)
                    return 1
                record = retarget_record(args.id, args.url)
                print(f"Dynamic QR {args.id} retargeted.")
                print(f"Old target: {old['target']}")
                print(f"New target: {record['target']}")
                print("The printed code stays the same — "
                      "no reprint needed.")
                return 0
            if args.dynamic_command == "list":
                records = list_records()
                if not records:
                    print("No dynamic QR codes yet.")
                    return 0
                print(f"{'ID':<8} {'Status':<8} {'Expires':<20} Target")
                for record in records:
                    status = "EXPIRED" if is_expired(record) else "active"
                    expires = record["expires"] or "-"
                    name = f" ({record['name']})" if record.get("name") else ""
                    print(f"{record['id']:<8} {status:<8} {expires:<20} "
                          f"{record['target']}{name}")
                return 0
            if args.dynamic_command == "delete":
                from qrforge.dynamic import delete_record

                if delete_record(args.id):
                    print(f"Dynamic QR {args.id} deleted.")
                    return 0
                print(f"No dynamic QR with ID {args.id!r}.",
                      file=sys.stderr)
                return 1
            return 2
        if args.command == "scans":
            report = scan_report(days=args.days)
            if report["total"] == 0:
                print("No scans recorded yet.")
                return 0
            print(f"Total scans: {report['total']}")
            most_id, most_count = report["most_scanned"]
            print(f"Most scanned: {most_id} ({most_count} scans)")
            print("\nScans per code:")
            for code_id, count in report["by_code"].items():
                print(f"  {code_id}: {count}")
            print("\nScans per day:")
            for day, count in report["by_day"].items():
                print(f"  {day}: {count}")
            return 0
        if args.command == "templates":
            from qrforge.templates import list_templates

            for name, settings in sorted(list_templates().items()):
                details = ", ".join(
                    f"{field}={value}" for field, value in settings.items()
                )
                print(f"{name}: {details}")
            return 0
        if args.command == "web":
            from qrforge.web import run_app

            print(f"QRForge web demo on http://{args.host}:{args.port}")
            print("Press Ctrl+C to stop.")
            run_app(args.host, args.port)
            return 0
        if args.command == "info":
            config = QRConfig(args.data, error_correction=args.error_correction)
            info = describe_qr(config)
            print(f"Data: {info['data']}")
            print(f"Data length: {info['data_length']} characters")
            print(f"QR version: {info['version']}")
            print(f"Error correction: {info['error_correction']} "
                  f"({info['recovery']} recovery)")
            print(f"Modules: {info['modules']} x {info['modules']}")
            print(f"Image size: {info['image_size_px']} x {info['image_size_px']} px")
            return 0
    except (ValueError, FileNotFoundError) as exc:
        print(f"qrforge: error: {exc}", file=sys.stderr)
        return 2
    return 2
