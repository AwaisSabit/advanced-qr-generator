"""Caption frames for QR codes: a "Scan me" line under the code.

A frame is a plain strip below the QR image with a caption centred
in it — the kind of label printed menus and shop posters carry.
Frames are a PNG feature (like logos); SVG output stays a plain
vector code.
"""

from PIL import Image, ImageDraw, ImageFont


def add_frame(image, caption, fill="black", back="white",
              padding=12, font_size=28):
    """Add a caption line under a QR image.

    Returns a new image: the code on top, the caption centred
    below it on a plain background. The caption strip is the text
    height plus padding on both sides. The frame is widened when
    the caption is wider than the code.
    """
    if not caption or not caption.strip():
        raise ValueError("A frame needs a caption.")
    caption = caption.strip()
    font = ImageFont.load_default(size=font_size)
    probe = Image.new("RGB", (1, 1))
    probe_draw = ImageDraw.Draw(probe)
    bbox = probe_draw.textbbox((0, 0), caption, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    width = max(image.width, text_w + 2 * padding)
    caption_h = text_h + 2 * padding
    framed = Image.new("RGB", (width, image.height + caption_h), back)
    framed.paste(image, ((width - image.width) // 2, 0))
    draw = ImageDraw.Draw(framed)
    draw.text(
        ((width - text_w) // 2 - bbox[0], image.height + padding - bbox[1]),
        caption, font=font, fill=fill,
    )
    return framed
