from __future__ import annotations

import pytest

from app.frame_tv import FrameError, FrameResult
from tests.support import png_bytes


class RecordingFrameClient:
    def __init__(self, *, error: Exception | None = None, token: str | None = "tok-1") -> None:
        self.error = error
        self.token = token
        self.sent: list[dict] = []

    def send(self, *, host, image, token=None, matte="none", show=True) -> FrameResult:
        self.sent.append(
            {"host": host, "image": image, "token": token, "matte": matte, "show": show}
        )
        if self.error:
            raise self.error
        return FrameResult(content_id="F-123", token=self.token, displayed=show)


@pytest.fixture()
def frame_client(require_s3):
    from app.main import app, get_frame_client

    recording = RecordingFrameClient()
    app.dependency_overrides[get_frame_client] = lambda: recording
    yield recording
    app.dependency_overrides.pop(get_frame_client, None)


def _upload_token(client) -> str:
    files = {"file": ("a.png", png_bytes(800, 800), "image/png")}
    url = client.post("/api/images", files=files, data={"fit": "cover"}).json()["url"]
    return url.rsplit("/", 1)[-1]


def test_send_to_frame_uploads_stored_image(client, frame_client):
    token = _upload_token(client)

    response = client.post("/api/frame/send", json={"token": token, "host": "192.168.1.5"})

    assert response.status_code == 200
    body = response.json()
    assert body["content_id"] == "F-123"
    assert body["tv_token"] == "tok-1"
    assert body["displayed"] is True

    sent = frame_client.sent[0]
    assert sent["host"] == "192.168.1.5"
    assert len(sent["image"]) > 0


def test_send_to_frame_unknown_token_is_404(client, frame_client):
    response = client.post("/api/frame/send", json={"token": "missing", "host": "192.168.1.5"})
    assert response.status_code == 404


def test_send_to_frame_blank_host_is_400(client, frame_client):
    token = _upload_token(client)
    response = client.post("/api/frame/send", json={"token": token, "host": "  "})
    assert response.status_code == 400


def test_send_to_frame_surfaces_tv_error_as_502(client, frame_client):
    frame_client.error = FrameError("TV unreachable")
    token = _upload_token(client)

    response = client.post("/api/frame/send", json={"token": token, "host": "192.168.1.5"})

    assert response.status_code == 502
    assert "unreachable" in response.json()["detail"].lower()
