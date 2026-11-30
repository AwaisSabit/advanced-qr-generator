"""Self-verification: prove a generated QR code really scans.

A QR code is only useful if a scanner can read it back. These
helpers close the loop: generate a code, decode it with OpenCV,
and compare the result with the payload that was intended.

The result is always reported honestly. ``verify_qr_image``
returns the decoded text alongside the pass/fail flag, so a
caller can see *what* the code actually holds — including when
a heavily styled code does not decode at all. Verification is
most reliable on standard-styled codes; gradients, rounded
modules and logos can make decoding fail, and that failure is
reported, not hidden.
"""

import io
from pathlib import Path

from qrforge.decode import decode_qr_image, decode_qr_image_bytes
from qrforge.generator import generate_image, save_qr
from qrforge.models import QRConfig


def verify_qr_image(path: str | Path, expected: str) -> tuple[bool, str | None]:
    """Check an image file decodes to ``expected``.

    Returns ``(passed, decoded)`` where ``decoded`` is the text
    actually read from the image (``None`` when nothing decoded).
    Raises ``FileNotFoundError`` for a missing file and
    ``ValueError`` for an unreadable image.
    """
    decoded = decode_qr_image(path)
    return decoded == expected, decoded


def verify_config(config: QRConfig) -> tuple[bool, str | None]:
    """Check a QR code renders and decodes back to its own data.

    The code is rendered to an in-memory PNG and decoded, so
    nothing is written to disk. Returns ``(passed, decoded)``.
    """
    buffer = io.BytesIO()
    generate_image(config).save(buffer, format="PNG")
    decoded = decode_qr_image_bytes(buffer.getvalue())
    return decoded == config.data, decoded


def verify_generated(config: QRConfig, output_path: str | Path) -> tuple[Path, bool]:
    """Save a QR code and verify the saved file decodes correctly.

    Returns ``(path_written, passed)``. The saved file is decoded
    from disk, so this checks the real artefact, not a render.
    """
    path = save_qr(config, output_path)
    passed, _decoded = verify_qr_image(path, config.data)
    return path, passed
