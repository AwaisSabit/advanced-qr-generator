"""Flask web demo for QRForge.

A small browser front end over the same library the CLI uses:
generate codes with styling, read and verify uploaded images,
manage dynamic QR codes, run a batch and browse example codes.
Run it with ``qrforge web`` (default http://127.0.0.1:5000).

The dynamic redirect route ``/r/<id>`` lives here too: it is
what a printed dynamic QR code points at. A hit resolves the
short ID to its current target, logs the scan (with the visitor's
user agent) and redirects; expired IDs get a 410 page and
unknown IDs a 404.
"""

import base64
import io
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request

from qrforge.dynamic import resolve_record
from qrforge.generator import generate_image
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
from qrforge.scans import log_scan
from qrforge.verify import verify_config

TEMPLATES_DIR = Path(__file__).parent / "templates"


def qr_image_data_uri(config: QRConfig) -> str:
    """Render a QR code to a base64 PNG data URI for an <img> tag."""
    buffer = io.BytesIO()
    generate_image(config).save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _style_from_form(form) -> dict:
    """Read the shared styling fields out of a submitted form."""
    gradient = form.get("gradient") or None
    gradient_colors = form.get("gradient_colors") or None
    colours = None
    if gradient_colors:
        parts = [part.strip() for part in gradient_colors.split(",")]
        if len(parts) == 2 and all(parts):
            colours = (parts[0], parts[1])
    return {
        "error_correction": form.get("error_correction") or "M",
        "fill_color": form.get("fill") or "black",
        "back_color": form.get("back") or "white",
        "module_shape": form.get("shape") or "square",
        "eye_shape": form.get("eye_shape") or "square",
        "gradient": gradient,
        "gradient_colors": colours,
        "frame_text": form.get("frame") or None,
    }


def _payload_from_form(form) -> str:
    """Build the QR payload for the chosen kind from a form."""
    kind = form.get("kind") or "text"
    if kind == "text":
        data = (form.get("data") or "").strip()
        if not data:
            raise ValueError("Enter some text or a URL to encode.")
        return data
    if kind == "wifi":
        return wifi_payload(
            form.get("ssid") or "",
            password=form.get("password") or None,
            security=form.get("security") or "WPA",
            hidden=bool(form.get("hidden")),
        )
    if kind == "vcard":
        return vcard_payload(
            form.get("name") or "",
            phone=form.get("phone") or None,
            email=form.get("email") or None,
            org=form.get("org") or None,
        )
    if kind == "email":
        return email_payload(
            form.get("address") or "",
            subject=form.get("subject") or None,
            body=form.get("body") or None,
        )
    if kind == "phone":
        return phone_payload(form.get("phone_number") or "")
    if kind == "sms":
        return sms_payload(
            form.get("sms_number") or "",
            message=form.get("sms_message") or None,
        )
    if kind == "geo":
        return geo_payload(
            form.get("lat") or "", form.get("lon") or "",
            query=form.get("query") or None,
        )
    if kind == "event":
        return calendar_payload(
            form.get("title") or "",
            form.get("start") or "",
            form.get("end") or "",
            location=form.get("location") or None,
            description=form.get("description") or None,
        )
    if kind == "whatsapp":
        return whatsapp_payload(
            form.get("wa_number") or "",
            message=form.get("wa_message") or None,
        )
    if kind == "upi":
        return upi_payload(
            form.get("payee_id") or "",
            payee_name=form.get("payee_name") or None,
            amount=form.get("amount") or None,
            note=form.get("note") or None,
        )
    if kind == "payment":
        return payment_link_payload(form.get("url") or "")
    raise ValueError(f"Unknown QR kind: {kind!r}.")


def create_app() -> Flask:
    """Build the Flask application."""
    app = Flask(__name__, template_folder=str(TEMPLATES_DIR))

    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/generate", methods=["GET", "POST"])
    def generate():
        image_uri = None
        verified = None
        decoded = None
        error = None
        data = ""
        if request.method == "POST":
            try:
                style = _style_from_form(request.form)
                template = request.form.get("template") or None
                if template:
                    # The template fills in the styling the form
                    # left at its default; a changed field wins.
                    from qrforge.templates import (
                        ARG_DEFAULTS,
                        ARG_FIELD_MAP,
                        get_template,
                    )

                    tpl = get_template(template)
                    field_to_arg = {v: k for k, v in ARG_FIELD_MAP.items()}
                    for field, value in tpl.items():
                        arg_name = field_to_arg.get(field)
                        if arg_name is None:
                            continue
                        current = style.get(field)
                        if current == ARG_DEFAULTS[arg_name] or current in (None, ""):
                            if field == "gradient_colors" and isinstance(
                                value, (list, tuple)
                            ):
                                value = tuple(value)
                            style[field] = value
                payload = _payload_from_form(request.form)
                data = payload
                logo_file = request.files.get("logo")
                if logo_file and logo_file.filename:
                    from PIL import Image

                    try:
                        with Image.open(io.BytesIO(logo_file.read())) as probe:
                            probe.verify()
                    except Exception:
                        raise ValueError(
                            "The uploaded logo is not a readable image file."
                        ) from None
                    logo_file.seek(0)
                import tempfile

                with tempfile.TemporaryDirectory() as tmp:
                    if logo_file and logo_file.filename:
                        logo_path = Path(tmp) / "logo.png"
                        logo_file.save(logo_path)
                        style["logo_path"] = str(logo_path)
                        try:
                            style["logo_scale"] = float(
                                request.form.get("logo_scale") or 0.2
                            )
                        except ValueError:
                            raise ValueError(
                                "Logo scale must be a number."
                            ) from None
                    config = QRConfig(payload, **style)
                    image_uri = qr_image_data_uri(config)
                    verified, decoded = verify_config(config)
            except (ValueError, KeyError) as exc:
                error = str(exc)
        return render_template(
            "generate.html", image_uri=image_uri, verified=verified,
            decoded=decoded, error=error, data=data,
            form=request.form,
        )

    @app.route("/read", methods=["GET", "POST"])
    def read():
        decoded = None
        found = None
        expected = ""
        passed = None
        error = None
        if request.method == "POST":
            from qrforge.decode import decode_qr_image_bytes

            expected = (request.form.get("expected") or "").strip()
            upload = request.files.get("image")
            if not upload or not upload.filename:
                error = "Choose a QR image file to upload."
            else:
                try:
                    decoded = decode_qr_image_bytes(upload.read())
                except ValueError as exc:
                    error = str(exc)
                found = decoded is not None
                if expected:
                    passed = decoded == expected
        return render_template(
            "read.html", decoded=decoded, found=found,
            expected=expected, passed=passed, error=error,
        )

    @app.route("/dynamic", methods=["GET", "POST"])
    def dynamic_page():
        from qrforge.dynamic import (
            create_record,
            delete_record,
            is_expired,
            list_records,
            retarget_record,
        )

        error = None
        created = None
        if request.method == "POST":
            action = request.form.get("action")
            try:
                if action == "create":
                    created = create_record(
                        request.form.get("target") or "",
                        name=request.form.get("name") or None,
                        expires=request.form.get("expires") or None,
                    )
                elif action == "retarget":
                    retarget_record(
                        request.form.get("id") or "",
                        request.form.get("new_target") or "",
                    )
                elif action == "delete":
                    delete_record(request.form.get("id") or "")
            except (ValueError, KeyError) as exc:
                error = str(exc)
        records = list_records()
        previews = {
            record["id"]: qr_image_data_uri(
                QRConfig(record["redirect_url"], error_correction="H")
            )
            for record in records
        }
        statuses = {
            record["id"]: ("EXPIRED" if is_expired(record) else "active")
            for record in records
        }
        return render_template(
            "dynamic.html", records=records, previews=previews,
            statuses=statuses, error=error, created=created,
        )

    @app.route("/batch", methods=["GET", "POST"])
    def batch_page():
        import csv
        import json
        import zipfile

        from flask import send_file

        from qrforge.batch import row_to_config

        error = None
        made = None
        if request.method == "POST":
            upload = request.files.get("file")
            if not upload or not upload.filename:
                error = "Choose a CSV or JSON file to upload."
            else:
                try:
                    name = upload.filename.lower()
                    raw = upload.read()
                    if name.endswith(".csv"):
                        text = raw.decode("utf-8")
                        rows = [dict(row) for row in csv.DictReader(io.StringIO(text))]
                    elif name.endswith(".json"):
                        rows = json.loads(raw.decode("utf-8"))
                        if not isinstance(rows, list) or not all(
                            isinstance(row, dict) for row in rows
                        ):
                            raise ValueError(
                                "A JSON batch file must hold a list of objects."
                            )
                    else:
                        raise ValueError("Upload a .csv or .json file.")
                    if not rows:
                        raise ValueError("No rows found in the uploaded file.")
                    buffer = io.BytesIO()
                    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                        for index, row in enumerate(rows, start=1):
                            config, output = row_to_config(row, index)
                            if output.lower().endswith(".svg"):
                                output = output[:-4] + ".png"
                            image_buffer = io.BytesIO()
                            generate_image(config).save(image_buffer, format="PNG")
                            zf.writestr(output, image_buffer.getvalue())
                    made = len(rows)
                    buffer.seek(0)
                    return send_file(
                        buffer, mimetype="application/zip",
                        as_attachment=True, download_name="qrforge-batch.zip",
                    )
                except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                    error = str(exc)
        return render_template("batch.html", error=error, made=made)

    @app.route("/gallery")
    def gallery():
        from qrforge.payloads import vcard_payload, wifi_payload
        from qrforge.templates import get_template

        examples = []

        def _add(title, description, config):
            examples.append({
                "title": title,
                "description": description,
                "image_uri": qr_image_data_uri(config),
                "data": config.data,
            })

        mugazi = get_template("mugazi")
        _add(
            "Mugazi Kitchen menu",
            "The Mugazi Kitchen brand template: deep red on cream, "
            "rounded modules and a 'Scan to order' frame.",
            QRConfig(
                "https://example.com/mugazi-kitchen/menu",
                error_correction=mugazi["error_correction"],
                fill_color=mugazi["fill_color"],
                back_color=mugazi["back_color"],
                module_shape=mugazi["module_shape"],
                eye_shape=mugazi["eye_shape"],
                frame_text=mugazi["frame_text"],
            ),
        )
        ticzen = get_template("ticzen")
        _add(
            "TICZEN store",
            "The TICZEN brand template: dark gold on ivory, square "
            "modules, kept dark on light so it still scans.",
            QRConfig(
                "https://example.com/ticzen",
                error_correction=ticzen["error_correction"],
                fill_color=ticzen["fill_color"],
                back_color=ticzen["back_color"],
                module_shape=ticzen["module_shape"],
                eye_shape=ticzen["eye_shape"],
                frame_text=ticzen["frame_text"],
            ),
        )
        _add(
            "Guest WiFi",
            "A WiFi code for the Mugazi Kitchen guest network — a "
            "phone that scans it offers to join.",
            QRConfig(wifi_payload("MugaziKitchen-Guest", "taste123")),
        )
        _add(
            "Contact card",
            "A vCard code: scan it and the phone offers to save the "
            "contact.",
            QRConfig(
                vcard_payload(
                    "Awais Sabit", phone="+92 300 1234567",
                    email="awaissabit@gmail.com", org="Mugazi Kitchen",
                ),
                module_shape="rounded",
                eye_shape="rounded",
            ),
        )
        return render_template("gallery.html", examples=examples)

    @app.route("/r/<code_id>")
    def redirect_code(code_id: str):
        status, target = resolve_record(code_id)
        if status == "ok":
            log_scan(
                code_id, "redirect",
                user_agent=request.headers.get("User-Agent"),
            )
            return redirect(target)
        if status == "expired":
            return render_template("expired.html", code_id=code_id), 410
        abort(404)

    return app


def run_app(host: str = "127.0.0.1", port: int = 5000) -> None:
    """Run the web app (blocking)."""
    create_app().run(host=host, port=port)
