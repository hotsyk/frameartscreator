from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class FrameOption(BaseModel):
    id: str
    name: str


class ReformatResult(BaseModel):
    url: str
    expires_at: datetime
    width: int
    height: int
    size_bytes: int


class FrameSendRequest(BaseModel):
    token: str
    host: str
    tv_token: str | None = None
    matte: str = "none"
    show: bool = True


class FrameSendResult(BaseModel):
    content_id: str
    tv_token: str | None = None
    displayed: bool
