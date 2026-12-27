from io import BytesIO

import pytest
from PIL import Image, UnidentifiedImageError

from p3news.pictures import MAX_WIDTH, optimize_picture


def create_image(size: tuple[int, int], mode: str = "RGB", **kwargs) -> bytes:
    buffer = BytesIO()
    Image.new(mode, size).save(buffer, **({"format": "PNG"} | kwargs))
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        ((2 * MAX_WIDTH, 1000), (MAX_WIDTH, 500)),
        ((MAX_WIDTH, 2000), (MAX_WIDTH, 2000)),
        ((300, 200), (300, 200)),
        ((100 * MAX_WIDTH, 10), (MAX_WIDTH, 1)),
    ],
)
def test_optimize_picture_caps_width(size, expected):
    content, new_size = optimize_picture(create_image(size))

    assert new_size == expected
    with Image.open(BytesIO(content)) as image:
        assert (image.format, image.size) == ("WEBP", expected)


def test_optimize_picture_applies_rotation():
    exif = Image.Exif()
    exif[0x0112] = 6  # orientation: rotated by 90 degrees

    content, size = optimize_picture(
        create_image((300, 200), format="JPEG", exif=exif.tobytes())
    )

    assert size == (200, 300)
    with Image.open(BytesIO(content)) as image:
        assert not image.getexif()


def test_optimize_picture_keeps_transparency():
    content, _ = optimize_picture(create_image((10, 10), "RGBA"))

    with Image.open(BytesIO(content)) as image:
        assert image.convert("RGBA").getpixel((5, 5))[3] == 0


def test_optimize_picture_fails_if_not_a_picture():
    with pytest.raises(UnidentifiedImageError):
        optimize_picture(b"<html></html>")
