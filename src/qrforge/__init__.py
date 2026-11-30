"""QRForge — an advanced QR code generator.

Build styled, branded and payload-specific QR codes (text, URLs, WiFi,
contacts, email, phone and SMS) with the ``qrcode`` library and Pillow.

Library example::

    from qrforge import QRConfig, save_qr
    from qrforge.payloads import wifi_payload

    config = QRConfig(wifi_payload("MyHomeWiFi", "secret123"),
                      error_correction="H", module_shape="rounded")
    save_qr(config, "wifi.png")
"""

from qrforge.decode import decode_qr_image
from qrforge.generator import describe_qr, generate_image, render_terminal, save_qr
from qrforge.verify import verify_config, verify_generated, verify_qr_image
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

__version__ = "2.0.0"

__all__ = [
    "__version__",
    "QRConfig",
    "decode_qr_image",
    "describe_qr",
    "generate_image",
    "render_terminal",
    "save_qr",
    "calendar_payload",
    "email_payload",
    "geo_payload",
    "payment_link_payload",
    "phone_payload",
    "sms_payload",
    "upi_payload",
    "vcard_payload",
    "verify_config",
    "verify_generated",
    "verify_qr_image",
    "whatsapp_payload",
    "wifi_payload",
]
