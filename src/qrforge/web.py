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

from pathlib import Path

from flask import Flask, abort, redirect, render_template, request

from qrforge.dynamic import resolve_record
from qrforge.scans import log_scan

TEMPLATES_DIR = Path(__file__).parent / "templates"


def create_app() -> Flask:
    """Build the Flask application."""
    app = Flask(__name__, template_folder=str(TEMPLATES_DIR))

    @app.route("/")
    def home():
        return render_template("home.html")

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
