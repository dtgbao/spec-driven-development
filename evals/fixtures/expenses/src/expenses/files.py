"""Checks of the files that staff send."""
import re

from .errors import ValidationError

SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"%PDF-": "application/pdf",
}


def content_type(data: bytes) -> str:
    """The type from the first bytes. The file name is not proof."""
    for start, kind in SIGNATURES.items():
        if data.startswith(start):
            return kind
    raise ValidationError("the file is not a PNG, JPEG or PDF")


def safe_name(name: str) -> str:
    """The last part of a path, with only letters, digits, dots, hyphens and underscores."""
    last = re.split(r"[\\/]", name)[-1]
    clean = re.sub(r"[^A-Za-z0-9._-]+", "-", last).strip(".-")
    if not clean:
        raise ValidationError("the file has no usable name")
    return clean
