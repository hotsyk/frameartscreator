from __future__ import annotations

from app.frames import DEFAULT_FRAMES
from app.imaging import FRAME_SIZE, Fill, FillKind, FitMode, render_for_frame
from tests.support import png_bytes


def test_default_library_exposes_named_frames():
    ids = {frame.id for frame in DEFAULT_FRAMES.list()}
    assert {"classic-black", "gallery-white", "natural-oak"} <= ids


def test_frame_fill_renders_canvas_bordered_with_frame_color():
    frame = DEFAULT_FRAMES.get("classic-black")
    result = render_for_frame(
        png_bytes(800, 800),
        FitMode.CONTAIN,
        Fill(FillKind.FRAME, frame_id=frame.id),
        DEFAULT_FRAMES,
    )

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == frame.frame_color


def test_frame_fill_without_library_falls_back_to_black_pad():
    result = render_for_frame(
        png_bytes(800, 800), FitMode.CONTAIN, Fill(FillKind.FRAME, frame_id="classic-black")
    )

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == (0, 0, 0)
