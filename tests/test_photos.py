import json

import pytest

from p3news.photos import crop_box, parse_photo_urls


VALOVA_URL = (
    "https://static.programydovoleb.cz/2026/csu_kv_rk/0917/1292292/735980e046.webp"
)


@pytest.fixture
def election(read_fixture):
    return json.loads(read_fixture("programydovoleb.json"))


def find_candidate(election: dict, surname: str) -> dict:
    candidates = election["list"][0]["$kandidati"]
    return next(c for c in candidates if c["PRIJMENI"] == surname)


def parse(election: dict) -> dict[str, str]:
    return parse_photo_urls(json.dumps(election).encode())


def test_parse_photo_urls(read_fixture):
    urls = parse_photo_urls(read_fixture("programydovoleb.json"))

    assert urls == {"Jana Valová": VALOVA_URL}


def test_elected_who_is_not_a_candidate_is_an_error(election):
    election["list"][0]["$kandidati"] = []

    with pytest.raises(ValueError, match="not among candidates"):
        parse(election)


def test_more_photos_of_one_person_is_an_error(election):
    photos = find_candidate(election, "Valová")["$data"]["photo"]
    photos.append(photos[0])

    with pytest.raises(ValueError, match="Jana Valová has 2 photos"):
        parse(election)


def test_unknown_status_of_photo_is_an_error(election):
    find_candidate(election, "Valová")["$data"]["photo"][0]["status"] = 0

    with pytest.raises(ValueError, match="status"):
        parse(election)


def test_two_elected_of_the_same_name_is_an_error(election):
    papez = find_candidate(election, "Papež")
    papez["JMENO"], papez["PRIJMENI"] = "Jana", "Valová"

    with pytest.raises(ValueError, match="Two elected"):
        parse(election)


@pytest.mark.parametrize("count", [0, 2])
def test_unexpected_number_of_elections_is_an_error(election, count):
    election["list"] = election["list"] * count

    with pytest.raises(ValueError, match="one election"):
        parse(election)


@pytest.mark.parametrize(
    ("faces", "size", "box"),
    [
        ([(100, 100, 80, 80)], (400, 400), (70, 72, 210, 212)),
        # the largest
        ([(0, 0, 20, 20), (100, 100, 80, 80)], (400, 400), (70, 72, 210, 212)),
        # near the edge
        ([(0, 0, 80, 80)], (400, 400), (0, 0, 140, 140)),
        # near the other edge
        ([(320, 320, 80, 80)], (400, 400), (260, 260, 400, 400)),
        # not enough space
        ([(10, 10, 80, 80)], (100, 200), (0, 2, 100, 102)),
    ],
)
def test_crop_box(faces, size, box):
    assert crop_box(faces, size) == box


def test_no_face_is_an_error():
    with pytest.raises(ValueError, match="No face"):
        crop_box([], (400, 400))
