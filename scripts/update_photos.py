"""
Save cropped photos of elected members of the council to src/p3news/photos/

Run as: uv run --group photos python scripts/update_photos.py
"""

from io import BytesIO

import cv2
import numpy
from PIL import Image
from slugify import slugify

from p3news.photos import ELECTION_URL, crop_box, parse_photo_urls
from p3news.portraits import PHOTOS_PATH
from p3news.web import create_client, download


CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
UPSCALE = 3  # the detector misses faces in the small photos


def detect_faces(
    photo: Image.Image, cascade: cv2.CascadeClassifier
) -> list[tuple[float, float, float, float]]:
    """Return faces in the photo as (x, y, width, height)"""
    large = photo.resize(
        (photo.width * UPSCALE, photo.height * UPSCALE), Image.Resampling.LANCZOS
    )
    faces = cascade.detectMultiScale(
        numpy.asarray(large.convert("L")), 1.05, 8, minSize=(60, 60)
    )
    return [tuple(int(value) / UPSCALE for value in face) for face in faces]


def crop_photo(content: bytes, cascade: cv2.CascadeClassifier) -> Image.Image:
    """Return the photo cropped to a square around the face"""
    photo = Image.open(BytesIO(content)).convert("RGB")
    return photo.crop(crop_box(detect_faces(photo, cascade), photo.size))


def main() -> None:
    cascade = cv2.CascadeClassifier(CASCADE_PATH)
    if cascade.empty():
        raise RuntimeError(f"Couldn't load {CASCADE_PATH}")

    with create_client() as client:
        urls = parse_photo_urls(download(client, ELECTION_URL).content)
        for name, url in urls.items():
            try:
                photo = crop_photo(download(client, url).content, cascade)
                path = PHOTOS_PATH / f"{slugify(name)}.webp"
                photo.save(path, format="WEBP", quality=80, method=6)
            except Exception as e:
                e.add_note(f"Photo of {name} at {url}")
                raise
            print(f"{name}: {photo.width}x{photo.height}")


if __name__ == "__main__":
    main()
