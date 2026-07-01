from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.storage import ImageStore


def test_put_then_get_round_trips(store):
    token = store.put(b"frame-bytes", "image/jpeg")

    stored = store.get(token)
    assert stored is not None
    assert stored.data == b"frame-bytes"
    assert stored.content_type == "image/jpeg"
    assert stored.expires_at > stored.created_at


def test_unknown_token_returns_none(store):
    assert store.get("missing-token") is None


def test_expired_image_is_evicted(settings, require_s3):
    well_past_ttl = settings.ttl_seconds + 120
    store = ImageStore.from_settings(
        settings, now=lambda: datetime.now(timezone.utc) + timedelta(seconds=well_past_ttl)
    )
    store.ensure_bucket()

    token = store.put(b"stale", "image/jpeg")
    assert store.get(token) is None
    assert store.get(token) is None
