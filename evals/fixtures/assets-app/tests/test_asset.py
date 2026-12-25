"""The rules of an asset, with no database and no bucket."""

import pytest

from assets.asset import MB, Asset, IllegalChange, Kind, Refused, Status, check_content, check_file

ASSET = Asset("1", "ana", "u", "cat.photo.PNG", Kind.IMAGE, 5, 0)
PROCESSING = ASSET.uploaded()


@pytest.mark.parametrize(
    "name, size, code",
    [
        ("notes.pdf", 5, "wrong_type"),
        ("noname", 5, "wrong_type"),
        ("a.png", 0, "empty_file"),
        ("a.png", 20 * MB + 1, "too_large"),
        ("a.mov", 500 * MB + 1, "too_large"),
    ],
)
def test_a_wrong_file_is_refused(name, size, code):
    with pytest.raises(Refused) as e:
        check_file(name, size)
    assert e.value.code == code


@pytest.mark.parametrize("name, size, kind", [("a.JPG", 20 * MB, Kind.IMAGE), ("a.mov", 500 * MB, Kind.VIDEO)])
def test_a_file_at_the_limit_is_accepted(name, size, kind):
    assert check_file(name, size) is kind


@pytest.mark.parametrize(
    "start, kind",
    [
        (b"\xff\xd8\xff\xe0" + bytes(12), Kind.IMAGE),
        (b"\x89PNG\r\n\x1a\n" + bytes(8), Kind.IMAGE),
        (b"RIFF\0\0\0\0WEBPVP8 ", Kind.IMAGE),
        (b"\0\0\0\x18ftypmp42\0\0\0\0", Kind.VIDEO),
    ],
)
def test_the_content_decides_the_kind(start, kind):
    check_content(kind, start)
    with pytest.raises(Refused):
        check_content(Kind.VIDEO if kind is Kind.IMAGE else Kind.IMAGE, start)


def test_a_sound_file_with_the_start_of_webp_is_refused():
    with pytest.raises(Refused):
        check_content(Kind.IMAGE, b"RIFF\0\0\0\0WAVEfmt ")


def test_the_third_failed_attempt_is_the_end():
    first = PROCESSING.attempt_failed("Damaged.", 100)
    second = first.attempt_failed("Damaged.", 200)
    third = second.attempt_failed("Damaged.", 300)
    assert [(a.status, a.attempts, a.retry_at, a.reason) for a in (first, second, third)] == [
        (Status.PROCESSING, 1, 110, None),
        (Status.PROCESSING, 2, 230, None),
        (Status.FAILED, 3, 230, "Damaged."),
    ]


@pytest.mark.parametrize(
    "change", [ASSET.processed, PROCESSING.uploaded, PROCESSING.processed().processed, PROCESSING.processed().uploaded]
)
def test_an_illegal_change_of_the_status_is_refused(change):
    with pytest.raises(IllegalChange):
        change()


def test_the_download_has_the_extension_of_the_copy():
    assert ASSET.download_name == "cat.photo.webp"
