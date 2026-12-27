from io import BytesIO
from itertools import pairwise

import pytest
from PIL import Image

from p3news.portraits import PHOTOS_PATH, draw_portrait, photo_path, read_photo


TOLERANCE = 12
BORDER_COLOR = (0xA4, 0xE7, 0xCD)
GREEN = (0x01, 0x64, 0x3E)
BLUE = (0, 0, 255)
COALITION_URL = "https://www.praha3.cz/getFile/id:846510/type:medium/nazory-koalice.jpg"
OPPOSITION_URL = (
    "https://www.praha3.cz/getFile/id:846994/type:medium/nazory-opozice.jpg"
)


def create_image(size: tuple[int, int], color: tuple[int, int, int]) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="WEBP", lossless=True)
    return buffer.getvalue()


def open_image(data: bytes) -> Image.Image:
    return Image.open(BytesIO(data)).convert("RGB")


def assert_color(image: Image.Image, point: tuple[int, int], expected: tuple) -> None:
    actual = image.getpixel(point)
    assert all(abs(a - e) <= TOLERANCE for a, e in zip(actual, expected)), (
        f"{point}: {actual} is not {expected}"
    )


def test_portrait_is_in_the_middle():
    result = draw_portrait(create_image((100, 100), BLUE), COALITION_URL)

    image = Image.open(BytesIO(result))
    assert image.size == (600, 337)
    assert image.format == "WEBP"
    image = open_image(result)
    # circle: x 180-420, y 48-288, center (300, 168)
    assert_color(image, (300, 168), BLUE)
    assert_color(image, (300, 62), BLUE)
    assert_color(image, (300, 52), BORDER_COLOR)
    assert_color(image, (184, 168), BORDER_COLOR)
    assert_color(image, (415, 168), BORDER_COLOR)
    assert_color(image, (300, 283), BORDER_COLOR)
    assert_color(image, (300, 42), GREEN)
    assert_color(image, (174, 168), GREEN)
    assert_color(image, (426, 168), GREEN)
    assert_color(image, (300, 294), GREEN)


def test_coalition_has_plain_background():
    image = open_image(draw_portrait(create_image((100, 100), BLUE), COALITION_URL))

    for x in range(600):
        assert_color(image, (x, 20), GREEN)


def test_opposition_has_striped_background():
    image = open_image(draw_portrait(create_image((100, 100), BLUE), OPPOSITION_URL))

    for y in (20, 320):
        is_light = [image.getpixel((x, y))[0] > 90 for x in range(600)]
        stripes = sum(b and not a for a, b in pairwise(is_light))
        assert 60 <= stripes <= 64
        assert 0.1 < sum(is_light) / 600 < 0.3
    # stripes rise to the right
    light = [x for x in range(100, 500) if image.getpixel((x, 20))[0] > 150]
    assert light
    assert all(image.getpixel((x - 10, 30))[0] > 90 for x in light)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.praha3.cz/getFile/id:1/type:medium/budova.jpg",
        "https://www.praha3.cz/getFile/id:1/type:medium/nove-nazory-opozice.jpg",
        "https://www.praha3.cz/nazory-opozice.jpg/budova.jpg",
    ],
)
def test_unknown_picture_is_an_error(url):
    with pytest.raises(ValueError, match="budova|nove-nazory"):
        draw_portrait(create_image((100, 100), BLUE), url)


def test_photo_which_is_not_square_is_an_error():
    with pytest.raises(ValueError, match="square"):
        draw_portrait(create_image((100, 120), BLUE), COALITION_URL)


def test_photo_path():
    assert photo_path("Matěj Michalk Žaloudek") == (
        PHOTOS_PATH / "matej-michalk-zaloudek.webp"
    )


def test_read_photo():
    assert read_photo("Michal Papež").startswith(b"RIFF")
    assert read_photo("Nikdo Neznámý") is None


def test_photos_are_small_squares():
    files = sorted(PHOTOS_PATH.glob("*.webp"))

    assert files
    for path in files:
        assert path.stat().st_size < 20_000, path
        with Image.open(path) as image:
            assert image.width == image.height, path
            assert image.format == "WEBP", path
