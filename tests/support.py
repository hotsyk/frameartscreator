from __future__ import annotations

import io

from PIL import Image

from app.imaging import Color


def png_bytes(width: int, height: int, color: Color = (120, 30, 30)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="PNG")
    return buffer.getvalue()


def open_image(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))
