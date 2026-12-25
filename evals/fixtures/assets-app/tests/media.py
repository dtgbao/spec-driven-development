"""Makes the media files of the tests."""

import json
import subprocess
from pathlib import Path

from PIL import Image


def image(path: Path, width: int, height: int, mode: str = "RGB") -> Path:
    Image.linear_gradient("L").resize((width, height)).convert(mode).save(path)
    return path


def video(path: Path, width: int, height: int, seconds: int, *more: str) -> Path:
    source = f"testsrc2=size={width}x{height}:rate=10:duration={seconds}"
    pixels = "yuv420p" if width % 2 == height % 2 == 0 else "yuv444p"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i", source, *more]
        + ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", pixels, str(path)],
        check=True,
    )
    return path


def cut(source: Path, path: Path) -> Path:
    """The first half of a file: a correct start and a damaged content."""
    path.write_bytes(source.read_bytes()[: source.stat().st_size // 2])
    return path


def make_all(folder: Path) -> dict[str, Path]:
    files = {
        "png": image(folder / "cat.png", 640, 480),
        "wide": image(folder / "wide.jpg", 1601, 801),
        "mp4": video(folder / "clip.mp4", 320, 240, 1),
        "long": video(folder / "long.mp4", 1920, 1080, 120),
        "text": folder / "text.png",
    }
    files["text"].write_text("This is no image, but it has the name of one.")
    files["damaged"] = cut(files["png"], folder / "damaged.png")
    return files


def probe(path: Path) -> list[dict]:
    command = ["ffprobe", "-loglevel", "error", "-print_format", "json", "-show_streams", str(path)]
    return json.loads(subprocess.run(command, check=True, capture_output=True).stdout)["streams"]
