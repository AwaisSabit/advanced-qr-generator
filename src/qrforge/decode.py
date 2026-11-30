"""Decode QR codes from image files with OpenCV.

QRForge v1 could only write QR codes. This module reads them back,
which powers ``qrforge read``, ``qrforge verify`` and the web read
page. Decoding uses ``cv2.QRCodeDetector`` from
``opencv-python-headless`` — no extra system library is needed.

A note on honesty: OpenCV's detector needs a clear, high-contrast
code. Heavily styled codes (gradients, rounded modules, logos)
may not decode; the verify feature reports pass/fail instead of
pretending every code is readable.
"""

from pathlib import Path

import cv2
import numpy as np


def _detector() -> cv2.QRCodeDetector:
    return cv2.QRCodeDetector()


def _to_gray(image_bytes: bytes) -> np.ndarray:
    """Decode raw image bytes to a single-channel (grayscale) array."""
    array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("Could not read the image data (not a valid image file).")
    return image


def decode_qr_image_bytes(image_bytes: bytes) -> str | None:
    """Decode the first QR code found in raw image bytes.

    Returns the decoded text, or ``None`` when no QR code is found.
    """
    gray = _to_gray(image_bytes)
    data, _points, _straight = _detector().detectAndDecode(gray)
    return data or None


def decode_qr_image(path: str | Path) -> str | None:
    """Decode the first QR code found in an image file.

    Raises ``FileNotFoundError`` when the file does not exist and
    ``ValueError`` when the file is not a readable image.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")
    return decode_qr_image_bytes(path.read_bytes())


def decode_qr_image_multi(path: str | Path) -> list[str]:
    """Decode every QR code found in an image file.

    Returns a list of decoded texts (empty when none are found).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")
    gray = _to_gray(path.read_bytes())
    ok, decoded, _points, _straight = _detector().detectAndDecodeMulti(gray)
    if not ok or decoded is None:
        return []
    return [text for text in decoded if text]
