from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw
from slugify import slugify


PHOTOS_PATH = Path(__file__).parent / "photos"

MEDIA_TYPE = "image/webp"
BORDER_COLOR = "#A4E7CD"
# sizes for a picture whose shorter side is BASE_SIZE px, scaled otherwise
BASE_SIZE = 337
PORTRAIT_SIZE = 156
BORDER_WIDTH = 10
MARGIN = 20
SUPERSAMPLING = 4


def add_portrait(picture: bytes, photo: bytes) -> bytes:
    """Draw a square photo into a circle in the bottom right corner of a picture"""
    source = Image.open(BytesIO(photo)).convert("RGB")
    if source.width != source.height:
        raise ValueError(f"photo must be square, got {source.size}")

    image = Image.open(BytesIO(picture)).convert("RGBA")
    scale = min(image.size) / BASE_SIZE
    size = round(PORTRAIT_SIZE * scale)
    border = round(BORDER_WIDTH * scale)
    margin = round(MARGIN * scale)
    x = image.width - margin - size
    y = image.height - margin - size

    border_fill = Image.new("RGBA", (size, size), BORDER_COLOR)
    image.paste(border_fill, (x, y), circle_mask(size))

    inner_size = size - 2 * border
    inner_photo = source.resize((inner_size, inner_size), Image.Resampling.LANCZOS)
    image.paste(inner_photo, (x + border, y + border), circle_mask(inner_size))

    buffer = BytesIO()
    image.save(buffer, format="WEBP", quality=90)
    return buffer.getvalue()


def circle_mask(size: int) -> Image.Image:
    """Return an antialiased circle mask of the given size"""
    large = Image.new("L", (size * SUPERSAMPLING,) * 2, 0)
    ImageDraw.Draw(large).ellipse((0, 0, large.width - 1, large.height - 1), fill=255)
    return large.resize((size, size), Image.Resampling.LANCZOS)


def photo_path(name: str) -> Path:
    """Return where the photo of a person is stored"""
    return PHOTOS_PATH / f"{slugify(name)}.webp"


def read_photo(name: str) -> bytes | None:
    """Return the bytes of the photo of a person, or None if there is none"""
    path = photo_path(name)
    if not path.is_file():
        return None
    return path.read_bytes()
