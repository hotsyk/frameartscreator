from __future__ import annotations

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, EndpointConnectionError

KEY_PREFIX = "images/"
LIFECYCLE_RULE_ID = "expire-frame-images"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class StoredImage:
    data: bytes
    content_type: str
    created_at: datetime
    expires_at: datetime


class ImageStore:
    def __init__(
        self,
        *,
        bucket: str,
        ttl_seconds: int,
        endpoint_url: str | None = None,
        region: str = "us-east-1",
        access_key: str | None = None,
        secret_key: str | None = None,
        now: Callable[[], datetime] = _utcnow,
    ) -> None:
        self._bucket = bucket
        self._ttl = timedelta(seconds=ttl_seconds)
        self._now = now
        self._client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version="s3v4", retries={"max_attempts": 3}),
        )

    @classmethod
    def from_settings(cls, settings, now: Callable[[], datetime] = _utcnow) -> ImageStore:
        return cls(
            bucket=settings.s3_bucket,
            ttl_seconds=settings.ttl_seconds,
            endpoint_url=settings.s3_endpoint_url,
            region=settings.s3_region,
            access_key=settings.s3_access_key_id,
            secret_key=settings.s3_secret_access_key,
            now=now,
        )

    def ensure_bucket(self, *, attempts: int = 15, delay: float = 1.0) -> None:
        last_error: Exception | None = None
        for _ in range(attempts):
            try:
                self._create_bucket_if_missing()
                self._apply_lifecycle()
                return
            except EndpointConnectionError as error:
                last_error = error
                time.sleep(delay)
        raise RuntimeError("object store is unreachable") from last_error

    def put(self, data: bytes, content_type: str = "image/jpeg") -> str:
        token = secrets.token_urlsafe(16)
        self._client.put_object(
            Bucket=self._bucket, Key=self._key(token), Body=data, ContentType=content_type
        )
        return token

    def get(self, token: str) -> StoredImage | None:
        try:
            response = self._client.get_object(Bucket=self._bucket, Key=self._key(token))
        except ClientError:
            return None

        created_at = response["LastModified"]
        expires_at = created_at + self._ttl
        if self._now() >= expires_at:
            self.delete(token)
            return None

        return StoredImage(
            data=response["Body"].read(),
            content_type=response.get("ContentType", "image/jpeg"),
            created_at=created_at,
            expires_at=expires_at,
        )

    def delete(self, token: str) -> None:
        self._client.delete_object(Bucket=self._bucket, Key=self._key(token))

    def _create_bucket_if_missing(self) -> None:
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except ClientError:
            self._client.create_bucket(Bucket=self._bucket)

    def _apply_lifecycle(self) -> None:
        self._client.put_bucket_lifecycle_configuration(
            Bucket=self._bucket,
            LifecycleConfiguration={
                "Rules": [
                    {
                        "ID": LIFECYCLE_RULE_ID,
                        "Status": "Enabled",
                        "Filter": {"Prefix": KEY_PREFIX},
                        "Expiration": {"Days": 1},
                    }
                ]
            },
        )

    def _key(self, token: str) -> str:
        return f"{KEY_PREFIX}{token}.jpg"
