from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import ImageColor, UnidentifiedImageError

from app.config import get_settings
from app.frame_tv import FrameClient, FrameError, SamsungFrameClient
from app.frames import DEFAULT_FRAMES
from app.imaging import FRAME_SIZE, Fill, FillKind, FitMode, reformat_for_frame
from app.models import FrameOption, FrameSendRequest, FrameSendResult, ReformatResult
from app.storage import ImageStore

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}

settings = get_settings()
store = ImageStore.from_settings(settings)
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.ensure_bucket()
    yield


app = FastAPI(title="Frame Art Creator", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {"frames": DEFAULT_FRAMES.list(), "ttl_hours": settings.ttl_seconds // 3600},
    )


@app.get("/api/frames", response_model=list[FrameOption])
def list_frames() -> list[FrameOption]:
    return [FrameOption(id=frame.id, name=frame.name) for frame in DEFAULT_FRAMES.list()]


@app.post("/api/images", response_model=ReformatResult)
async def create_image(
    file: UploadFile = File(...),
    fit: str = Form("cover"),
    fill: str = Form("black"),
    color: str | None = Form(None),
    frame_id: str | None = Form(None),
) -> ReformatResult:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(415, "Unsupported image type")

    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Image is too large")

    fit_mode = _parse_fit(fit)
    fill_spec = _parse_fill(fill, color, frame_id) if fit_mode is FitMode.CONTAIN else None
    try:
        jpeg = reformat_for_frame(data, fit_mode, fill_spec, DEFAULT_FRAMES)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "Could not read the image")

    token = store.put(jpeg, "image/jpeg")
    width, height = FRAME_SIZE
    return ReformatResult(
        url=f"{settings.public_base_url}/i/{token}",
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=settings.ttl_seconds),
        width=width,
        height=height,
        size_bytes=len(jpeg),
    )


def get_frame_client() -> FrameClient:
    return SamsungFrameClient(
        port=settings.tv_port, timeout=settings.tv_timeout, token_file=settings.tv_token_file
    )


@app.post("/api/frame/send", response_model=FrameSendResult)
async def send_to_frame(
    payload: FrameSendRequest, frame: FrameClient = Depends(get_frame_client)
) -> FrameSendResult:
    host = payload.host.strip()
    if not host:
        raise HTTPException(400, "TV host/IP is required")

    stored = store.get(payload.token)
    if stored is None:
        raise HTTPException(404, "Image not found or expired")

    try:
        result = await run_in_threadpool(
            frame.send,
            host=host,
            image=stored.data,
            token=payload.tv_token,
            matte=payload.matte,
            show=payload.show,
        )
    except FrameError as error:
        raise HTTPException(502, str(error))

    return FrameSendResult(
        content_id=result.content_id, tv_token=result.token, displayed=result.displayed
    )


@app.get("/i/{token}")
def serve_image(token: str) -> Response:
    stored = store.get(token)
    if stored is None:
        raise HTTPException(404, "Not found or expired")
    return Response(
        content=stored.data,
        media_type=stored.content_type,
        headers={"Cache-Control": f"public, max-age={settings.ttl_seconds}"},
    )


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


def _parse_fit(fit: str) -> FitMode:
    try:
        return FitMode(fit)
    except ValueError:
        raise HTTPException(400, "Invalid fit option")


def _parse_fill(fill: str, color: str | None, frame_id: str | None) -> Fill:
    try:
        kind = FillKind(fill)
    except ValueError:
        raise HTTPException(400, "Invalid fill option")

    if kind is FillKind.COLOR:
        if not color:
            raise HTTPException(400, "A color is required for the color fill")
        try:
            ImageColor.getrgb(color)
        except ValueError:
            raise HTTPException(400, "Invalid color")

    if kind is FillKind.FRAME and (not frame_id or DEFAULT_FRAMES.get(frame_id) is None):
        raise HTTPException(400, "Unknown frame")

    return Fill(kind=kind, color=color, frame_id=frame_id)
