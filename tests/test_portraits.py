from io import BytesIO

import pytest
from PIL import Image

from p3news.portraits import PHOTOS_PATH, add_portrait, photo_path, read_photo


TOLERANCE = 12
BORDER_COLOR = (0xA4, 0xE7, 0xCD)
RED = (255, 0, 0)
BLUE = (0, 0, 255)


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


def test_portrait_is_in_bottom_right_corner():
    picture = create_image((600, 337), RED)
    photo = create_image((100, 100), BLUE)

    result = add_portrait(picture, photo)

    image = Image.open(BytesIO(result))
    assert image.size == (600, 337)
    assert image.format == "WEBP"
    image = open_image(result)
    # circle: x 424-580, y 161-317, center (502, 239)
    assert_color(image, (502, 239), BLUE)
    assert_color(image, (502, 175), BLUE)
    assert_color(image, (502, 166), BORDER_COLOR)
    assert_color(image, (429, 239), BORDER_COLOR)
    assert_color(image, (575, 239), BORDER_COLOR)
    assert_color(image, (502, 312), BORDER_COLOR)
    assert_color(image, (590, 239), RED)
    assert_color(image, (502, 327), RED)
    assert_color(image, (428, 165), RED)
    assert_color(image, (300, 100), RED)


def test_portrait_scales_with_picture():
    picture = create_image((1200, 674), RED)
    photo = create_image((100, 100), BLUE)

    image = open_image(add_portrait(picture, photo))

    assert_color(image, (1004, 478), BLUE)
    assert_color(image, (1004, 332), BORDER_COLOR)
    assert_color(image, (1180, 478), RED)


def test_portrait_fits_into_tall_picture():
    picture = create_image((337, 600), RED)
    photo = create_image((100, 100), BLUE)

    image = open_image(add_portrait(picture, photo))

    assert_color(image, (239, 502), BLUE)
    assert_color(image, (239, 429), BORDER_COLOR)
    assert_color(image, (327, 502), RED)


def test_photo_which_is_not_square_is_an_error():
    picture = create_image((600, 337), RED)
    photo = create_image((100, 120), BLUE)

    with pytest.raises(ValueError, match="square"):
        add_portrait(picture, photo)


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
