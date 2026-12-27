from io import BytesIO
from math import ceil
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw
from slugify import slugify


PHOTOS_PATH = Path(__file__).parent / "photos"

MEDIA_TYPE = "image/webp"
PICTURE_SIZE = (600, 337)
BACKGROUND_COLOR = "#01643E"
BORDER_COLOR = "#A4E7CD"
PORTRAIT_SIZE = 240
BORDER_WIDTH = 8
SUPERSAMPLING = 4

# measured in the picture praha3.cz has for the opposition
STRIPE_COLOR = "#C9F2E2"
STRIPE_SPACING = 9.5625  # horizontally
STRIPE_WIDTH = 1.5

# names of generic pictures on praha3.cz, and whether they have stripes
BACKGROUNDS = {"nazory-koalice.jpg": False, "nazory-opozice.jpg": True}


def draw_portrait(photo: bytes, picture_url: str) -> bytes:
    """Draw a square photo in a circle on the background of a generic picture"""
    source = Image.open(BytesIO(photo)).convert("RGB")
    if source.width != source.height:
        raise ValueError(f"photo must be square, got {source.size}")

    image = draw_background(has_stripes(picture_url))
    x = (image.width - PORTRAIT_SIZE) // 2
    y = (image.height - PORTRAIT_SIZE) // 2
    image.paste(
        BORDER_COLOR,
        (x, y, x + PORTRAIT_SIZE, y + PORTRAIT_SIZE),
        circle_mask(PORTRAIT_SIZE),
    )

    inner_size = PORTRAIT_SIZE - 2 * BORDER_WIDTH
    inner_photo = source.resize((inner_size, inner_size), Image.Resampling.LANCZOS)
    image.paste(
        inner_photo, (x + BORDER_WIDTH, y + BORDER_WIDTH), circle_mask(inner_size)
    )

    buffer = BytesIO()
    image.save(buffer, format="WEBP", quality=90)
    return buffer.getvalue()


def has_stripes(picture_url: str) -> bool:
    """Tell if the generic picture is the striped one, for the opposition"""
    name = urlsplit(picture_url).path.rpartition("/")[2]
    if name not in BACKGROUNDS:
        raise ValueError(f"Unknown picture of an opinion piece: {picture_url}")
    return BACKGROUNDS[name]


def draw_background(striped: bool) -> Image.Image:
    """Return the generic picture without the silhouette of a person"""
    width, height = (side * SUPERSAMPLING for side in PICTURE_SIZE)
    image = Image.new("RGB", (width, height), BACKGROUND_COLOR)
    if striped:
        draw = ImageDraw.Draw(image)
        spacing = STRIPE_SPACING * SUPERSAMPLING
        for i in range(1, ceil((width + height) / spacing)):
            draw.line(
                (i * spacing, 0, i * spacing - height, height),
                fill=STRIPE_COLOR,
                width=round(STRIPE_WIDTH * SUPERSAMPLING),
            )
    return image.resize(PICTURE_SIZE, Image.Resampling.LANCZOS)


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
