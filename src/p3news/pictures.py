from io import BytesIO

from PIL import Image, ImageOps


# The column of text is 576 px wide, the rest is for screens with a high density
MAX_WIDTH = 800
QUALITY = 75


def optimize_picture(picture: bytes) -> tuple[bytes, tuple[int, int]]:
    """Return a small WebP version of a picture, with its width and height"""
    image = ImageOps.exif_transpose(Image.open(BytesIO(picture)))
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    if image.width > MAX_WIDTH:
        height = max(1, round(image.height * MAX_WIDTH / image.width))
        image = image.resize((MAX_WIDTH, height), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, format="WEBP", quality=QUALITY, method=6, exif=b"")
    return buffer.getvalue(), image.size
