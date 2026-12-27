import json


# 176 are the municipal elections of 2026, 500097 is Praha 3
ELECTION_URL = "https://api.programydovoleb.cz/elections/fetch/176:500097"

CROP_WIDTH = 1.75  # of the width of the face
CROP_CENTER_Y = 0.52  # of the height of the face, from its top


def parse_photo_urls(content: bytes) -> dict[str, str]:
    """Return names of elected members of the council with URLs of their photos"""
    elections = json.loads(content)["list"]
    if len(elections) != 1:
        raise ValueError(f"Expected one election, got {len(elections)}")

    candidates = {c["id"]: c for c in elections[0]["$kandidati"]}
    names = set()
    urls = {}
    for elected in elections[0]["$zvoleni"]:
        candidate = candidates.get(elected["id"])
        if candidate is None:
            raise ValueError(f"Elected {elected['id']} is not among candidates")
        name = f"{candidate['JMENO']} {candidate['PRIJMENI']}"
        # photos are saved and looked up by names
        if name in names:
            raise ValueError(f"Two elected are called {name}")
        names.add(name)

        photos = candidate["$data"]["photo"]
        if len(photos) > 1:
            raise ValueError(f"{name} has {len(photos)} photos")
        for photo in photos:
            if photo["status"] != 1:
                raise ValueError(f"Photo of {name} has status {photo['status']}")
            urls[name] = photo["value"]
    return urls


def crop_box(
    faces: list[tuple[float, float, float, float]], size: tuple[int, int]
) -> tuple[int, int, int, int]:
    """Return a square around the largest face which fits into a photo of the size"""
    if not faces:
        raise ValueError("No face found")
    x, y, width, height = max(faces, key=lambda face: face[2] * face[3])
    side = round(min(CROP_WIDTH * width, *size))
    left = round(x + width / 2 - side / 2)
    top = round(y + CROP_CENTER_Y * height - side / 2)
    left = max(0, min(left, size[0] - side))
    top = max(0, min(top, size[1] - side))
    return left, top, left + side, top + side
