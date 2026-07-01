from __future__ import annotations

from dataclasses import dataclass

from PIL import Image

from app.imaging import FRAME_SIZE, Color, contain_within, paste_centered


@dataclass(frozen=True)
class DrawnFrame:
    id: str
    name: str
    frame_color: Color
    matte_color: Color
    frame_fraction: float = 0.035
    matte_fraction: float = 0.05

    def compose(self, image: Image.Image) -> Image.Image:
        unit = min(FRAME_SIZE)
        border = round(unit * self.frame_fraction)
        matte = round(unit * self.matte_fraction)

        canvas = Image.new("RGB", FRAME_SIZE, self.frame_color)
        inner = Image.new(
            "RGB", (FRAME_SIZE[0] - 2 * border, FRAME_SIZE[1] - 2 * border), self.matte_color
        )

        window = (inner.width - 2 * matte, inner.height - 2 * matte)
        paste_centered(inner, contain_within(image, window))
        canvas.paste(inner, (border, border))
        return canvas


class FrameLibrary:
    def __init__(self, frames: list[DrawnFrame]) -> None:
        self._frames = {frame.id: frame for frame in frames}

    def list(self) -> list[DrawnFrame]:
        return list(self._frames.values())

    def get(self, frame_id: str) -> DrawnFrame | None:
        return self._frames.get(frame_id)

    def compose(self, image: Image.Image, frame_id: str) -> Image.Image:
        frame = self._frames.get(frame_id)
        if frame is None:
            raise KeyError(frame_id)
        return frame.compose(image)


DEFAULT_FRAMES = FrameLibrary(
    [
        DrawnFrame("classic-black", "Classic Black", (18, 18, 18), (245, 245, 240)),
        DrawnFrame("gallery-white", "Gallery White", (250, 250, 250), (225, 225, 225)),
        DrawnFrame("natural-oak", "Natural Oak", (150, 111, 51), (238, 230, 214)),
    ]
)
