# Author Photos Implementation Plan

**Status:** waiting for approval

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pictures of opinion pieces show the photo of their author in a circle.

**Architecture:** A script run by hand keeps cropped photos in the package. `build` draws them into pictures of opinion pieces and saves the results to the website. The feed and the website link the results, the bot uploads them from the disk.

**Tech Stack:** Python 3.15, Pillow, OpenCV 4 (only the script), pytest

**Spec:** `docs/superpowers/specs/2026-12-27-author-photos-design.md`

## Global Constraints

- For a picture whose shorter side is 337 px: circle 156 px wide including a 10 px border, 20 px from the right and bottom edges. Otherwise scaled by `min(width, height) / 337`.
- Border color `#A4E7CD`. Output is WebP of the same size as the original.
- Photos are in `src/p3news/photos/<slugified name>.webp`. The script never deletes any.
- `opencv-python-headless>=4.14,<5` is only in the dependency group `photos`, never among the app's dependencies.
- Functions either compute or do I/O. Parse strictly, raise on anything unexpected. A docstring with a single sentence has no period at the end.
- Never run `p3news post`, it posts publicly.

## Review Focus

- Author without a photo: original picture, a log message, exit code 0 (Task 2).
- Picture which isn't an image: only that article is left out (Task 2).
- Picture of a different size than 600×337: the circle scales and stays inside (Task 1).
- Picture edited by `build` but the website not deployed yet: the bot doesn't touch the network for it (Task 3).
- Several faces detected, or a face near the edge of the photo: the largest one, the crop stays inside the photo (Task 4).

---

### Task 1: Draw a photo into a picture

**Implementer:** cheap

**Files:**
- Create: `src/p3news/portraits.py`, `tests/test_portraits.py`
- Modify: `pyproject.toml`, `uv.lock` (`uv add pillow`)

**Interfaces:**
- Produces: `add_portrait(picture: bytes, photo: bytes) -> bytes`, pure, returns WebP
- Produces: `read_photo(name: str) -> bytes | None`, reads `PHOTOS_PATH / f"{slugify(name)}.webp"`, `None` if there's no such file
- Produces: `PHOTOS_PATH: Path`, the `photos` directory next to the module

- [ ] **Step 1: Write failing tests.** A helper `create_image(size, color) -> bytes` makes a single-color lossless WebP. Colors come out of lossy WebP slightly different, so compare each channel with a tolerance of 12.

```python
def test_portrait_is_in_bottom_right_corner():
    # red picture 600x337, blue photo 100x100
    # size stays (600, 337), format is WEBP
    # circle: x 424-580, y 161-317, center (502, 239)
    # (502, 239) and (502, 175) blue: photo
    # (502, 166), (429, 239), (575, 239), (502, 312) #A4E7CD: border
    # (590, 239), (502, 327), (428, 165), (300, 100) red: margins, corner of the box, picture

def test_portrait_scales_with_picture():
    # red picture 1200x674: (1004, 478) blue, (1004, 332) mint, (1180, 478) red

def test_portrait_fits_into_tall_picture():
    # red picture 337x600: (239, 502) blue, (327, 502) red

def test_photo_which_is_not_square_is_an_error():
    # photo 100x120: ValueError, match="square"

def test_read_photo():
    # read_photo("Michal Papež") starts with b"RIFF", read_photo("Nikdo Neznámý") is None

def test_photos_are_small_squares():
    # every file in PHOTOS_PATH is a square WEBP under 20 kB; there's at least one
```

- [ ] **Step 2: Run** `uv run pytest tests/test_portraits.py`. Expected: FAIL, no module `p3news.portraits`.
- [ ] **Step 3: Implement.** Draw circles as masks four times larger and scale them down with `LANCZOS`, so that the edges are smooth. Paste a circle of the border color, then the photo resized to the inner circle. Save with `quality=90`.
- [ ] **Step 4: Run** `uv run pytest` and `uv run ruff check`. Expected: PASS.
- [ ] **Step 5: Commit** `draw photos of authors into pictures`.

### Task 2: Edit pictures of opinion pieces in `build`

**Implementer:** sonnet (changes the flow of data across several modules)

**Files:**
- Modify: `src/p3news/models.py`, `src/p3news/pages.py`, `src/p3news/feed.py`, `src/p3news/cli.py`, `tests/test_cli.py`, `tests/test_pages.py`

**Interfaces:**
- Consumes: `add_portrait`, `read_photo` from Task 1
- Produces: `Article.image_path: Path | None = None`, the edited picture on the disk, as a path relative to where `build` ran if the output path was relative
- Produces: `Story.author: str | None = None`, set by `create_story()` from `parse_author()`
- Produces: `SITE_URL = "https://honzajavorek.github.io/p3news/"` and `picture_path(story: Story) -> str` in `pages.py`; `feed.py` uses `SITE_URL` instead of its literal

- [ ] **Step 1: Write failing tests.**

`tests/test_pages.py`: `picture_path(story)` is `article_path(story)` with `articles/` replaced by `images/` and `.html` by `.webp`.

`tests/test_cli.py`: extend the mock handler so that `/picture.webp` returns a real 600×337 WebP with its content type. Articles have `author_in_lead=True` and `image_url="https://example.com/picture.webp"`.

```python
def test_build_adds_photo_of_author(...):
    # lead "Michal Papež (ODS)"
    # exit code 0; exactly one file in site/images, 600x337 WEBP, different from the original
    # story.image_path is that file
    # story.image_url == SITE_URL + "images/" + its name
    # the feed's enclosure has that href, type "image/webp", length == size of the file
    # the article's page contains that URL

def test_build_keeps_picture_without_photo_of_author(...):
    # lead "Nikdo Neznámý (ODS)"
    # exit code 0; image_url unchanged, image_path is None, no site/images
    # caplog contains "No photo of Nikdo Neznámý"

def test_build_leaves_out_article_with_broken_picture(...):
    # lead "Michal Papež (ODS)", image_url "https://example.com/a" which returns HTML; second article is fine
    # exit code 1, "Failed articles: <url of the first>", the feed has only the second

def test_build_keeps_picture_of_other_articles(...):
    # author_in_lead=False: image_url unchanged, image_path is None
```

- [ ] **Step 2: Run** `uv run pytest tests/test_cli.py tests/test_pages.py`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** In the `try` of `fetch_stories()`, after `create_story()`, call a new `edit_picture(client: httpx2.Client, story: Story, site_path: Path) -> Story`. It returns the story unchanged if it has no author, no `image_url` or no photo (logged as a warning), otherwise downloads the picture, writes the edited one and returns `story.model_copy(update=...)`. `fetch_stories()` gets `site_path` as an argument. `fetch_images()` takes the size of stories with `image_path` from the disk, without a request.
- [ ] **Step 4: Run** `uv run pytest` and `uv run ruff check`. Expected: PASS.
- [ ] **Step 5: Try it for real:** `uv run p3news build -w 0.2`, it doesn't post anything. Expected: `site/images/` has pictures of the opinion pieces, one per author with a photo. Look at one.
- [ ] **Step 6: Commit** `show authors in pictures of opinion pieces`.

### Task 3: Upload edited pictures from the disk

**Implementer:** cheap

**Files:**
- Modify: `src/p3news/bot.py`, `tests/test_bot.py`

**Interfaces:**
- Consumes: `Article.image_path` from Task 2

- [ ] **Step 1: Write failing tests.** Make `MastodonServer` remember the bodies of requests to `/api/v2/media`.

```python
def test_edited_picture_is_uploaded_from_disk(create_article, tmp_path):
    # image_path is a file with b"edited", image_url is set as well
    # the web client's handler raises AssertionError on any request
    # one post, one upload, b"edited" in the uploaded body

def test_missing_edited_picture_is_an_error(create_article, tmp_path):
    # image_path doesn't exist: FileNotFoundError, nothing posted
```

- [ ] **Step 2: Run** `uv run pytest tests/test_bot.py`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement** in `post_articles()`: with `image_path`, upload its bytes as `image/webp`. Otherwise it works as before.
- [ ] **Step 4: Run** `uv run pytest` and `uv run ruff check`. Expected: PASS.
- [ ] **Step 5: Commit** `post edited pictures from the disk`.

### Task 4: Script which updates the photos

**Implementer:** sonnet (an external API and cropping)

**Files:**
- Create: `src/p3news/photos.py`, `scripts/update_photos.py`, `tests/test_photos.py`, `tests/fixtures/programydovoleb.json`, `src/p3news/photos/*.webp` (25 files)
- Modify: `pyproject.toml`, `uv.lock` (`uv add --group photos "opencv-python-headless>=4.14,<5"`), `README.md`, `docs/issues/opinion-pieces.md`

`src/p3news/photos.py` next to the directory `src/p3news/photos/` works, a module wins over a directory without `__init__.py`.

**Interfaces:**
- Consumes: `PHOTOS_PATH` from Task 1, `create_client`, `download` from `p3news.web`
- Produces: `parse_photo_urls(content: bytes) -> dict[str, str]`, names of elected members to URLs of their photos
- Produces: `crop_box(faces: list[tuple[float, float, float, float]], size: tuple[int, int]) -> tuple[int, int, int, int]`, faces are `(x, y, width, height)`, the result is `(left, top, right, bottom)` for Pillow

The API: `https://api.programydovoleb.cz/elections/fetch/176:500097` (176 are the municipal elections of 2026, 500097 is Praha 3). `list` has exactly one item. Its `$zvoleni` are the elected, its `$kandidati` all candidates, paired by `id`. A candidate has `JMENO`, `PRIJMENI` and `$data.photo`, a list with at most one item among the elected, with the URL in `value` and `status` 1.

- [ ] **Step 1: Save the fixture:** the response of the API reduced to `code` and `list[0]` with `$zvoleni` and `$kandidati` of Jana Valová (elected, photo), Michal Papež (elected, no photo) and one candidate who has a photo but wasn't elected. Keep only `id`, `JMENO`, `PRIJMENI`, `MANDAT` and `$data.photo`.
- [ ] **Step 2: Write failing tests.**

```python
def test_parse_photo_urls(read_fixture):
    # == {"Jana Valová": "https://static.programydovoleb.cz/2026/csu_kv_rk/0917/1292292/735980e046.webp"}

def test_elected_who_is_not_a_candidate_is_an_error(read_fixture):
    # drop $kandidati from the parsed fixture: raises ValueError

def test_more_photos_of_one_person_is_an_error(read_fixture):
    # duplicate Valová's photo: raises ValueError

@pytest.mark.parametrize(("faces", "size", "box"), [
    ([(100, 100, 80, 80)], (400, 400), (70, 72, 210, 212)),
    ([(0, 0, 20, 20), (100, 100, 80, 80)], (400, 400), (70, 72, 210, 212)),  # the largest
    ([(0, 0, 80, 80)], (400, 400), (0, 0, 140, 140)),  # near the edge
    ([(320, 320, 80, 80)], (400, 400), (260, 260, 400, 400)),  # near the other edge
    ([(10, 10, 80, 80)], (100, 200), (0, 2, 100, 102)),  # not enough space
])
def test_crop_box(faces, size, box): ...

def test_no_face_is_an_error():
    # crop_box([], (400, 400)): ValueError, match="No face"
```

- [ ] **Step 3: Run** `uv run pytest tests/test_photos.py`. Expected: FAIL, no module.
- [ ] **Step 4: Implement.** The side of the crop is `round(min(1.75 * width, *size))`. Its center is `x + width / 2`, `y + 0.52 * height`. `left` and `top` are rounded and then moved so that the crop is inside the photo.
- [ ] **Step 5: Write the script.** For each photo: convert to RGB, enlarge three times with `LANCZOS`, convert to gray, detect with `haarcascade_frontalface_default.xml` and `detectMultiScale(gray, 1.05, 8, minSize=(60, 60))`, divide the faces by three, crop the original, save as WebP with `quality=80, method=6`. Print the name and the size of the crop. Errors say whose photo failed.
- [ ] **Step 6: Run it:** `uv run --group photos python scripts/update_photos.py`. Expected: 25 names, 29 files in `src/p3news/photos/`, the four from odspraha3.cz unchanged in `git status`. Make a contact sheet in a temporary directory and look at it: each photo shows one face, not cut off.
- [ ] **Step 7: Update the docs.** `README.md`: how to run the script, that it overwrites but never deletes, and that `build` draws the photos into pictures. `docs/issues/opinion-pieces.md`: what remains is the party in the picture, photos of Traub, Patočková, Šobrová, Plášek, Ille and Sláma, and a sharper one of Bartko.
- [ ] **Step 8: Run** `uv run pytest`, `uv run ruff check` and `uv run ruff format --check`. Expected: PASS.
- [ ] **Step 9: Commit** `add photos of council members and a script to update them`.
