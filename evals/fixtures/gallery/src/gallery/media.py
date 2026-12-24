"""The image and video formats of the cameras, and their processing.

RIMG: b"RIMG", width and height (2 bytes each, big-endian), then width * height gray pixels.
RVID: b"RVID", width, height and the number of frames (2 bytes each), then the frames.
"""

import struct

from .errors import AssetError

IMAGE, VIDEO = b"RIMG", b"RVID"


def kind(data: bytes) -> str:
    """Return "image" or "video", or refuse the file."""
    if data[:4] == IMAGE and len(data) > 8:
        width, height = struct.unpack(">HH", data[4:8])
        name, size = "image", 8 + width * height
    elif data[:4] == VIDEO and len(data) > 10:
        width, height, frames = struct.unpack(">HHH", data[4:10])
        name, size = "video", 10 + width * height * frames
    else:
        raise AssetError("not an image or a video")
    if len(data) != size or width % 2 or height % 2:
        raise AssetError(f"damaged {name}")
    return name


def half(frame: bytes, width: int, height: int) -> bytes:
    """Scale one frame to half of its width and height. Each new pixel is the mean of four pixels."""
    out = bytearray()
    for y in range(0, height, 2):
        top, low = frame[y * width : (y + 1) * width], frame[(y + 1) * width : (y + 2) * width]
        for x in range(0, width, 2):
            out.append((top[x] + top[x + 1] + low[x] + low[x + 1]) // 4)
    return bytes(out)


def process(data: bytes) -> bytes:
    """Return the file with each frame at half size, in the same format."""
    if kind(data) == "image":
        width, height = struct.unpack(">HH", data[4:8])
        return IMAGE + struct.pack(">HH", width // 2, height // 2) + half(data[8:], width, height)
    width, height, frames = struct.unpack(">HHH", data[4:10])
    size = width * height
    small = [half(data[10 + n * size : 10 + (n + 1) * size], width, height) for n in range(frames)]
    return VIDEO + struct.pack(">HHH", width // 2, height // 2, frames) + b"".join(small)
