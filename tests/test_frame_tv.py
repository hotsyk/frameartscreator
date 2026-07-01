from __future__ import annotations

import pytest

from app.frame_tv import FrameError, FrameResult, SamsungFrameClient


class FakeArt:
    def __init__(self, supported: bool = True, fail_on: str | None = None) -> None:
        self._supported = supported
        self._fail_on = fail_on
        self.calls: list[tuple] = []

    def supported(self) -> bool:
        return self._supported

    def upload(self, image, file_type="png", matte="shadowbox_polar"):
        self.calls.append(("upload", file_type, matte, bytes(image)))
        if self._fail_on == "upload":
            raise RuntimeError("upload boom")
        return "MY-F0001"

    def select_image(self, content_id, show=True):
        self.calls.append(("select_image", content_id, show))

    def set_artmode(self, mode):
        self.calls.append(("set_artmode", mode))


class FakeTV:
    def __init__(self, art: FakeArt, token: str = "tok-new") -> None:
        self._art = art
        self.token = token
        self.closed = False

    def art(self) -> FakeArt:
        return self._art

    def close(self) -> None:
        self.closed = True


def _client(tv: FakeTV, **kwargs):
    captured: dict = {}

    def connect(**connect_kwargs):
        captured.update(connect_kwargs)
        return tv

    return SamsungFrameClient(connect=connect, **kwargs), captured


def test_send_uploads_jpeg_and_displays():
    art = FakeArt()
    tv = FakeTV(art)
    client, captured = _client(tv, port=8002)

    result = client.send(host="10.0.0.5", image=b"jpegdata", token="old", matte="none")

    assert isinstance(result, FrameResult)
    assert result.content_id == "MY-F0001"
    assert result.token == "tok-new"
    assert result.displayed is True
    assert ("upload", "JPEG", "none", b"jpegdata") in art.calls
    assert ("select_image", "MY-F0001", True) in art.calls
    assert ("set_artmode", "on") in art.calls
    assert tv.closed is True
    assert captured["host"] == "10.0.0.5"
    assert captured["port"] == 8002
    assert captured["token"] == "old"


def test_send_without_show_skips_display():
    art = FakeArt()
    tv = FakeTV(art)
    client, _ = _client(tv)

    result = client.send(host="10.0.0.5", image=b"x", show=False)

    assert result.displayed is False
    assert all(call[0] != "set_artmode" for call in art.calls)


def test_unsupported_tv_raises_frame_error():
    tv = FakeTV(FakeArt(supported=False))
    client, _ = _client(tv)

    with pytest.raises(FrameError):
        client.send(host="10.0.0.5", image=b"x")
    assert tv.closed is True


def test_upload_failure_is_wrapped_and_connection_closed():
    tv = FakeTV(FakeArt(fail_on="upload"))
    client, _ = _client(tv)

    with pytest.raises(FrameError):
        client.send(host="10.0.0.5", image=b"x")
    assert tv.closed is True
