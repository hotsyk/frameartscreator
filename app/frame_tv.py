from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class FrameResult:
    content_id: str
    token: str | None
    displayed: bool


class FrameError(Exception):
    """The TV could not be reached or rejected the upload."""


class FrameClient(Protocol):
    def send(
        self,
        *,
        host: str,
        image: bytes,
        token: str | None = None,
        matte: str = "none",
        show: bool = True,
    ) -> FrameResult: ...


def _default_connect(*, host: str, port: int, token: str | None, token_file: str | None, timeout: float) -> Any:
    from samsungtvws import SamsungTVWS

    return SamsungTVWS(
        host=host,
        port=port,
        token=token,
        token_file=token_file,
        timeout=timeout,
        name="Frame Art Creator",
    )


class SamsungFrameClient:
    def __init__(
        self,
        *,
        port: int = 8002,
        timeout: float = 10.0,
        token_file: str | None = None,
        connect: Callable[..., Any] = _default_connect,
    ) -> None:
        self._port = port
        self._timeout = timeout
        self._token_file = token_file
        self._connect = connect

    def send(
        self,
        *,
        host: str,
        image: bytes,
        token: str | None = None,
        matte: str = "none",
        show: bool = True,
    ) -> FrameResult:
        tv = self._connect(
            host=host,
            port=self._port,
            token=token,
            token_file=self._token_file,
            timeout=self._timeout,
        )
        try:
            art = tv.art()
            if not art.supported():
                raise FrameError("This TV does not report Art Mode support.")

            content_id = art.upload(image, file_type="JPEG", matte=matte)
            if show:
                art.select_image(content_id, show=True)
                art.set_artmode("on")

            return FrameResult(content_id=content_id, token=getattr(tv, "token", None), displayed=show)
        except FrameError:
            raise
        except Exception as error:
            raise FrameError(
                f"Could not reach the Frame TV at {host}. Make sure it is powered on, on the "
                f"same network as this server, and that you accepted the connection prompt on "
                f"the TV. ({error})"
            ) from error
        finally:
            _safe_close(tv)


def _safe_close(tv: Any) -> None:
    try:
        tv.close()
    except Exception:
        pass
