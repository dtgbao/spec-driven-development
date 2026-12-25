"""The processed copies. These tests need no bucket."""

import pytest
from PIL import Image

from assets.asset import Kind
from assets.convert import Damaged, Stopped, convert
from tests import media


@pytest.mark.parametrize(
    "size, wanted", [((1601, 801), (1600, 800)), ((1600, 900), (1600, 900)), ((30, 2000), (30, 2000))]
)
def test_an_image_becomes_webp_with_at_most_1600_pixels(tmp_path, size, wanted):
    convert(Kind.IMAGE, media.image(tmp_path / "a.png", *size), tmp_path / "a.webp", lambda: False)
    with Image.open(tmp_path / "a.webp") as copy:
        assert (copy.format, copy.size) == ("WEBP", wanted)


def test_a_phone_photo_keeps_its_rotation(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6  # turned by 90 degrees
    Image.new("RGB", (40, 20)).save(tmp_path / "a.jpg", exif=exif)
    convert(Kind.IMAGE, tmp_path / "a.jpg", tmp_path / "a.webp", lambda: False)
    with Image.open(tmp_path / "a.webp") as copy:
        assert copy.size == (20, 40)


def test_a_16_bit_image_keeps_its_grays(tmp_path):
    Image.new("I;16", (10, 10), 0x8000).save(tmp_path / "a.png")
    convert(Kind.IMAGE, tmp_path / "a.png", tmp_path / "a.webp", lambda: False)
    with Image.open(tmp_path / "a.webp") as copy:
        assert abs(copy.convert("L").getpixel((5, 5)) - 128) < 4


@pytest.mark.parametrize(
    "size, wanted", [((1280, 722), (1276, 720)), ((321, 241), (320, 240)), ((1280, 720), (1280, 720))]
)
def test_a_video_becomes_h264_with_at_most_720_pixels(tmp_path, size, wanted):
    convert(Kind.VIDEO, media.video(tmp_path / "a.mov", *size, 1), tmp_path / "a.mp4", lambda: False)
    [stream] = media.probe(tmp_path / "a.mp4")
    assert (stream["codec_name"], stream["pix_fmt"]) == ("h264", "yuv420p")
    assert (stream["width"], stream["height"]) == wanted


def test_a_video_keeps_its_sound(tmp_path):
    source = media.video(tmp_path / "a.mp4", 320, 240, 1, "-f", "lavfi", "-i", "sine=duration=1")
    convert(Kind.VIDEO, source, tmp_path / "b.mp4", lambda: False)
    assert [s["codec_name"] for s in media.probe(tmp_path / "b.mp4")] == ["h264", "aac"]


@pytest.mark.parametrize("kind", Kind)
def test_a_file_that_cannot_be_read_is_damaged(tmp_path, kind):
    (tmp_path / "bad").write_bytes(b"no media")
    with pytest.raises(Damaged):
        convert(kind, tmp_path / "bad", tmp_path / "copy.webp", lambda: False)


def test_a_conversion_can_be_stopped(tmp_path):
    with pytest.raises(Stopped):
        convert(Kind.IMAGE, media.image(tmp_path / "a.png", 10, 10), tmp_path / "a.webp", lambda: True)
