from __future__ import annotations

from app.imaging import FRAME_SIZE, Fill, FillKind, FitMode, render_for_frame
from tests.support import png_bytes

CANVAS_W, CANVAS_H = FRAME_SIZE
CENTER = (CANVAS_W // 2, CANVAS_H // 2)


def test_cover_fills_and_crops_a_large_image():
    art = (200, 10, 10)
    result = render_for_frame(png_bytes(4200, 2400, art), FitMode.COVER)

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == art


def test_cover_scales_a_small_image_up_to_fill():
    art = (10, 10, 200)
    result = render_for_frame(png_bytes(800, 600, art), FitMode.COVER)

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == art
    assert result.getpixel(CENTER) == art


def test_cover_is_the_default_fit():
    art = (10, 200, 10)
    result = render_for_frame(png_bytes(800, 600, art))

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == art


def test_contain_letterboxes_a_large_non_169_image():
    art = (200, 10, 10)
    result = render_for_frame(png_bytes(4000, 2400, art), FitMode.CONTAIN, Fill(FillKind.BLACK))

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == (0, 0, 0)
    assert result.getpixel(CENTER) == art


def test_contain_keeps_a_small_image_native_and_pads():
    art = (200, 10, 10)
    result = render_for_frame(png_bytes(1000, 500, art), FitMode.CONTAIN, Fill(FillKind.BLACK))

    assert result.size == FRAME_SIZE
    assert result.getpixel((0, 0)) == (0, 0, 0)
    assert result.getpixel(CENTER) == art


def test_contain_white_fill():
    result = render_for_frame(png_bytes(800, 800), FitMode.CONTAIN, Fill(FillKind.WHITE))
    assert result.getpixel((0, 0)) == (255, 255, 255)


def test_contain_custom_color_fill():
    result = render_for_frame(
        png_bytes(800, 800), FitMode.CONTAIN, Fill(FillKind.COLOR, color="#0000ff")
    )
    assert result.getpixel((0, 0)) == (0, 0, 255)


def test_contain_defaults_to_black_when_no_fill_given():
    result = render_for_frame(png_bytes(800, 800), FitMode.CONTAIN)
    assert result.getpixel((0, 0)) == (0, 0, 0)
