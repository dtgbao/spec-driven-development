"""Make the WebP copy of an image: python -m assets.webp ORIGINAL COPY."""

import sys
from pathlib import Path

from PIL import Image, ImageOps

MAX_WIDTH = 1600


def main(src: Path, dst: Path) -> int:
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)  # a phone saves the rotation as metadata, and the copy has no metadata
            w, h = im.size
            if w > MAX_WIDTH:
                im = im.resize((MAX_WIDTH, max(1, round(h * MAX_WIDTH / w))), Image.Resampling.LANCZOS)
            if im.mode.startswith("I"):
                im = im.convert("I").point(lambda v: v / 256).convert("L")
            if im.mode not in ("RGB", "RGBA"):
                alpha = "A" in im.mode or "transparency" in im.info
                im = im.convert("RGBA" if alpha else "RGB")
            im.save(dst, "WEBP", quality=80, method=4)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
