"""The adapter for S3, or for a service with the same API. Only this module knows boto3."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from assets.config import Settings

LINK_SECONDS = 15 * 60
MISSING = ("404", "NoSuchKey", "NotFound")


class BucketDown(Exception):
    """The bucket gives no answer or an error."""


class MissingFile(Exception):
    """The bucket has no file with this key."""


@contextmanager
def _errors() -> Iterator[None]:
    try:
        yield
    except ClientError as e:
        if e.response.get("Error", {}).get("Code") in MISSING:
            raise MissingFile from e
        raise BucketDown(str(e)) from e
    except (BotoCoreError, OSError) as e:
        raise BucketDown(str(e)) from e


class Bucket:
    def __init__(self, s: Settings) -> None:
        self.name = s.bucket_name
        self.s3 = boto3.client(
            "s3",
            endpoint_url=s.bucket_endpoint,
            aws_access_key_id=s.bucket_key_id,
            aws_secret_access_key=s.bucket_secret,
            region_name="us-east-1",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=2,
                read_timeout=10,
                retries={"max_attempts": 0},
            ),
        )

    def set_up(self, origin: str) -> None:
        """Make the bucket for the development, and let the browser upload to it from ORIGIN."""
        rule = {"AllowedOrigins": [origin], "AllowedMethods": ["PUT"], "AllowedHeaders": ["*"]}
        with _errors():
            if self.name not in [b["Name"] for b in self.s3.list_buckets()["Buckets"]]:
                self.s3.create_bucket(Bucket=self.name)
            self.s3.put_bucket_cors(Bucket=self.name, CORSConfiguration={"CORSRules": [rule]})

    def upload_link(self, key: str, size: int) -> str:
        """A link for one PUT. SIZE is in the signature, so the bucket refuses a file with another size."""
        params = {"Bucket": self.name, "Key": key, "ContentLength": size}
        return self.s3.generate_presigned_url("put_object", Params=params, ExpiresIn=LINK_SECONDS)

    def link(self, key: str, download_name: str | None = None) -> str:
        """A link to a file. With DOWNLOAD_NAME, the browser saves the file."""
        params = {"Bucket": self.name, "Key": key}
        if download_name:
            params["ResponseContentDisposition"] = f"attachment; filename*=UTF-8''{quote(download_name)}"
        return self.s3.generate_presigned_url("get_object", Params=params, ExpiresIn=LINK_SECONDS)

    def start_of(self, key: str) -> bytes:
        with _errors():
            return self.s3.get_object(Bucket=self.name, Key=key, Range="bytes=0-15")["Body"].read()

    def check(self, key: str) -> None:
        with _errors():
            self.s3.head_object(Bucket=self.name, Key=key)

    def download(self, key: str, path: Path) -> None:
        with _errors():
            self.s3.download_file(self.name, key, str(path))

    def put(self, key: str, path: Path, content_type: str) -> None:
        with _errors(), path.open("rb") as body:
            self.s3.put_object(Bucket=self.name, Key=key, Body=body, ContentType=content_type)

    def delete(self, *keys: str) -> None:
        """Delete the files. A file that does not exist is no error."""
        with _errors():
            for key in keys:
                self.s3.delete_object(Bucket=self.name, Key=key)

    def keys(self, prefix: str = "") -> list[str]:
        with _errors():
            pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.name, Prefix=prefix)
            return [item["Key"] for page in pages for item in page.get("Contents", [])]
