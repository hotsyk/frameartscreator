from __future__ import annotations

import io
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from PIL import Image, ImageColor, ImageOps

if TYPE_CHECKING:
    from app.frames import FrameLibrary

FRAME_SIZE: tuple[int, int] = (3840, 2160)
JPEG_QUALITY = 92

Color = tuple[int, int, int]


class FitMode(str, Enum):
    COVER = "cover"
    CONTAIN = "contain"


class FillKind(str, Enum):
    WHITE = "white"
    BLACK = "black"
    COLOR = "color"
    FRAME = "frame"


@dataclass(frozen=True)
class Fill:
    kind: FillKind
    color: str | None = None
    frame_id: str | None = None


def render_for_frame(
    data: bytes,
    fit: FitMode = FitMode.COVER,
    fill: Fill | None = None,
    frames: FrameLibrary | None = None,
) -> Image.Image:
    image = _load(data)
    if fit is FitMode.COVER:
        return _cover_crop(image)

    fill = fill or Fill(FillKind.BLACK)
    if fill.kind is FillKind.FRAME and frames is not None and fill.frame_id is not None:
        return frames.compose(image, fill.frame_id)
    return _contain_pad(image, _resolve_color(fill))


def reformat_for_frame(
    data: bytes,
    fit: FitMode = FitMode.COVER,
    fill: Fill | None = None,
    frames: FrameLibrary | None = None,
) -> bytes:
    return to_jpeg(render_for_frame(data, fit, fill, frames))


def to_jpeg(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.convert("RGB").save(
        buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True
    )
    return buffer.getvalue()


def contain_within(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    target_w, target_h = size
    scale = min(target_w / image.width, target_h / image.height, 1.0)
    if scale >= 1.0:
        return image
    resized = (round(image.width * scale), round(image.height * scale))
    return image.resize(resized, Image.LANCZOS)


def paste_centered(canvas: Image.Image, image: Image.Image) -> None:
    offset = ((canvas.width - image.width) // 2, (canvas.height - image.height) // 2)
    if image.mode in ("RGBA", "LA"):
        canvas.paste(image, offset, image)
    else:
        canvas.paste(image.convert("RGB"), offset)


def _load(data: bytes) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(io.BytesIO(data)))


def _cover_crop(image: Image.Image) -> Image.Image:
    return ImageOps.fit(image.convert("RGB"), FRAME_SIZE, method=Image.LANCZOS, centering=(0.5, 0.5))


def _contain_pad(image: Image.Image, color: Color) -> Image.Image:
    canvas = Image.new("RGB", FRAME_SIZE, color)
    paste_centered(canvas, contain_within(image, FRAME_SIZE))
    return canvas


def _resolve_color(fill: Fill) -> Color:
    if fill.kind is FillKind.WHITE:
        return (255, 255, 255)
    if fill.kind is FillKind.COLOR and fill.color:
        return ImageColor.getrgb(fill.color)[:3]
    return (0, 0, 0)
