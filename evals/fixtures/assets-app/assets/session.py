"""The session cookie: <member>.<end time>.<signature>. The members project makes it with the same secret."""

import hashlib
import hmac
import re

HEX64 = re.compile(r"[0-9a-f]{64}")
DIGITS = re.compile(r"[0-9]{1,12}")


def _sign(member: str, expires: str, secret: bytes) -> str:
    return hmac.new(secret, f"{member}.{expires}".encode(), hashlib.sha256).hexdigest()


def member_id(cookie: str | None, secret: bytes, now: int) -> str | None:
    if not cookie:
        return None
    parts = cookie.rsplit(".", 2)
    if len(parts) != 3:
        return None
    member, expires, sig = parts
    if not member or not DIGITS.fullmatch(expires) or not HEX64.fullmatch(sig):
        return None
    if not hmac.compare_digest(sig, _sign(member, expires, secret)):
        return None
    if int(expires) <= now:
        return None
    return member


def make_cookie(member: str, expires_at: int, secret: bytes) -> str:
    expires = str(expires_at)
    return f"{member}.{expires}.{_sign(member, expires, secret)}"
