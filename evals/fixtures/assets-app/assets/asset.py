"""The rules of an asset. This module does not know the web framework, the database or the bucket.

original:       the file that the member uploads. It stays in the temporary area of the bucket until the processing ends.
processed copy: the only file that a member can view or download.
"""

from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import PurePath

MB = 1_048_576
MAX_ATTEMPTS = 3
RETRY_AFTER = (10, 30)  # seconds before attempt 2 and attempt 3
UPLOAD_TIME = 24 * 3600  # seconds. After it, an upload that is not complete is removed
TEMPORARY = "incoming/"


class Kind(StrEnum):
    IMAGE = "image"
    VIDEO = "video"


class Status(StrEnum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


KINDS = {
    ".jpg": Kind.IMAGE, ".jpeg": Kind.IMAGE, ".png": Kind.IMAGE, ".webp": Kind.IMAGE,
    ".mp4": Kind.VIDEO, ".mov": Kind.VIDEO,
}  # fmt: skip
MAX_SIZE = {Kind.IMAGE: 20 * MB, Kind.VIDEO: 500 * MB}
EXTENSION = {Kind.IMAGE: ".webp", Kind.VIDEO: ".mp4"}  # of the processed copy
CONTENT_TYPE = {Kind.IMAGE: "image/webp", Kind.VIDEO: "video/mp4"}


class Refused(Exception):
    """The app does not accept the file. The member sees the message."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class IllegalChange(Exception):
    """The status of the asset does not permit this change."""


@dataclass(frozen=True)
class Asset:
    id: str
    owner_id: str
    upload_id: str  # the browser makes it. The same id is the same upload
    name: str
    kind: Kind
    size: int  # of the original, in bytes
    created_at: int
    status: Status = Status.UPLOADING
    attempts: int = 0
    retry_at: int = 0
    reason: str | None = None

    @property
    def original_key(self) -> str:
        return f"{TEMPORARY}{self.id}"

    @property
    def copy_key(self) -> str:
        return f"assets/{self.id}{EXTENSION[self.kind]}"

    @property
    def content_type(self) -> str:
        return CONTENT_TYPE[self.kind]

    @property
    def download_name(self) -> str:
        return PurePath(self.name).stem + EXTENSION[self.kind]

    def uploaded(self) -> "Asset":
        return self._change(Status.UPLOADING, status=Status.PROCESSING)

    def processed(self) -> "Asset":
        return self._change(Status.PROCESSING, status=Status.READY)

    def attempt_failed(self, reason: str, now: int) -> "Asset":
        attempts = self.attempts + 1
        if attempts < MAX_ATTEMPTS:
            return self._change(Status.PROCESSING, attempts=attempts, retry_at=now + RETRY_AFTER[attempts - 1])
        return self._change(Status.PROCESSING, attempts=attempts, status=Status.FAILED, reason=reason)

    def _change(self, only_from: Status, **values) -> "Asset":
        if self.status != only_from:
            raise IllegalChange(f"{self.id} is {self.status}, not {only_from}")
        return replace(self, **values)


def check_file(name: str, size: int) -> Kind:
    """The checks before the upload. The bucket then accepts only this exact size."""
    kind = KINDS.get(PurePath(name).suffix.lower())
    if kind is None:
        raise Refused("wrong_type", "This file type is not accepted. Use JPEG, PNG, WebP, MP4 or MOV.")
    if size <= 0:
        raise Refused("empty_file", "The file is empty.")
    if size > MAX_SIZE[kind]:
        raise Refused("too_large", f"The {kind} is larger than {MAX_SIZE[kind] // MB} MB.")
    return kind


def check_content(kind: Kind, start: bytes) -> None:
    """The check after the upload. START has the first 16 bytes. A wrong name cannot hide another file type."""
    webp = start[:4] == b"RIFF" and start[8:12] == b"WEBP"
    image = webp or start.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n"))
    video = start[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free")
    if not (image if kind is Kind.IMAGE else video):
        raise Refused("wrong_content", f"The content of the file is not an accepted {kind}.")
