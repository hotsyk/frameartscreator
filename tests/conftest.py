from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def settings():
    from app.config import Settings

    return Settings()


@pytest.fixture()
def require_s3(settings: Settings) -> None:
    if not settings.s3_endpoint_url:
        pytest.skip("S3 endpoint not configured; run via `make test`")


@pytest.fixture()
def store(settings: Settings, require_s3: None):
    from app.storage import ImageStore

    store = ImageStore.from_settings(settings)
    store.ensure_bucket()
    return store


@pytest.fixture()
def client(require_s3: None):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
