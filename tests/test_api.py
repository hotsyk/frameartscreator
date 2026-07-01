from __future__ import annotations

from app.imaging import FRAME_SIZE
from tests.support import open_image, png_bytes


def test_upload_returns_url_serving_canvas_sized_jpeg(client):
    files = {"file": ("art.png", png_bytes(900, 700, (10, 10, 200)), "image/png")}
    response = client.post("/api/images", files=files, data={"fill": "black"})

    assert response.status_code == 200
    body = response.json()
    assert (body["width"], body["height"]) == FRAME_SIZE

    token = body["url"].rsplit("/", 1)[-1]
    served = client.get(f"/i/{token}")
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/jpeg"
    assert open_image(served.content).size == FRAME_SIZE


def test_unknown_token_is_404(client):
    assert client.get("/i/unknown-token").status_code == 404


def test_non_image_upload_is_rejected(client):
    files = {"file": ("notes.txt", b"plain text", "text/plain")}
    response = client.post("/api/images", files=files, data={"fill": "black"})
    assert response.status_code == 415


def test_contain_frame_upload_succeeds(client):
    files = {"file": ("art.png", png_bytes(800, 800), "image/png")}
    response = client.post(
        "/api/images",
        files=files,
        data={"fit": "contain", "fill": "frame", "frame_id": "classic-black"},
    )
    assert response.status_code == 200


def test_cover_scales_small_image_up_to_the_edges(client):
    blue = (10, 10, 200)
    files = {"file": ("art.png", png_bytes(800, 800, blue), "image/png")}
    response = client.post("/api/images", files=files, data={"fit": "cover"})
    assert response.status_code == 200

    token = response.json()["url"].rsplit("/", 1)[-1]
    served = client.get(f"/i/{token}")
    corner = open_image(served.content).convert("RGB").getpixel((0, 0))
    assert corner != (0, 0, 0)
    assert corner[2] > corner[0]


def test_unknown_frame_is_rejected(client):
    files = {"file": ("art.png", png_bytes(800, 800), "image/png")}
    response = client.post(
        "/api/images", files=files, data={"fit": "contain", "fill": "frame", "frame_id": "nope"}
    )
    assert response.status_code == 400


def test_invalid_fit_is_rejected(client):
    files = {"file": ("art.png", png_bytes(800, 800), "image/png")}
    response = client.post("/api/images", files=files, data={"fit": "wat"})
    assert response.status_code == 400


def test_lists_available_frames(client):
    ids = {frame["id"] for frame in client.get("/api/frames").json()}
    assert "classic-black" in ids
