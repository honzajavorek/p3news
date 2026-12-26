# HTML Pages Implementation Plan

**Status:** waiting for approval

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish a plain HTML index and detail pages with full texts of articles next to the Atom feed.

**Architecture:** `build` downloads the page of each listed article, a pure function turns it into a lead and an HTML text, and pure functions render the website. Sources only say which elements to drop from their pages.

**Tech Stack:** Python 3.15, trafilatura, BeautifulSoup, Jinja2, pytest

**Spec:** `docs/superpowers/specs/2026-12-27-html-pages-design.md`

## Global Constraints

- Every page has `<meta name="robots" content="noindex, nofollow">`. No `robots.txt`, no CSS, no JavaScript.
- Pages are in Czech (`lang="cs"`). Pictures are linked from the source, not copied.
- The lead is the first paragraph of the text and is removed from the text. Only Aktuálně.cz parses the lead from the listing.
- An article which can't be downloaded or has no text is left out of everything, the rest is published, and the job fails at the end.
- Functions either compute or do I/O. Parse strictly, raise on anything unexpected. A docstring with a single sentence has no period at the end.
- `README.md` links the website.
- Never run `p3news post`, it posts publicly.

## Review Focus

- Article with a single paragraph: it has a lead and an empty text (Task 1), and its page renders (Task 2).
- Source HTML with a script, event handlers, `javascript:` links or broken tags: only harmless tags get to the page (Task 1).
- Title or lead with `<`, `&` or quotes: shown as written (Task 2).
- Two articles with the same title: each has its own page (Task 2).
- All articles of a source fail, or one fails: the others are published and the failed URLs are named (Task 3).

---

### Task 1: Extract the lead and the text from the page of an article

**Implementer:** sonnet (cleaning up HTML from real pages has edge cases)

**Files:**
- Create: `src/p3news/content.py`, `tests/test_content.py`, `tests/fixtures/articles/*.html`
- Modify: `src/p3news/sources/*.py` (add `DROP`), `src/p3news/sources/__init__.py`, `pyproject.toml`, `uv.lock`

**Interfaces:**
- Produces: `class Content(NamedTuple)` with `lead: str` (plain text) and `text: str` (HTML, can be empty)
- Produces: `extract_content(page: bytes, drop: Sequence[str], lead: str | None = None) -> Content`; `lead` is the one from the listing, if the source has it
- Produces: `DROP: Sequence[str]` in the `Source` protocol and in every source module

- [ ] **Step 1: Add the dependency.** `uv add trafilatura`. Importing it emits urllib3's `DependencyWarning`, which our `filterwarnings = ["error"]` turns into a failure, so make it `["error", "ignore:SOCKS support"]`.

- [ ] **Step 2: Save fixtures** to `tests/fixtures/articles/`, downloaded with `curl -sL -A 'Mozilla/5.0'`, one request per second. Remove contents of `<script>`, `<style>` and `<svg>` to make them smaller, keep everything else.

| File | URL |
|---|---|
| `praha3-gallery.html` | `https://www.praha3.cz/aktualne-z-trojky/zpravy/mikulasska-nadilka-pro-deti-ze-znevyhodnenych-rodin-n846654.htm` |
| `praha3-short.html` | `https://www.praha3.cz/aktualne-z-trojky/zpravy/policejni-okenko/hasici-zasahovali-u-pozaru-susicky-v-krasove-ulici-n846122.htm` |
| `zdopravy.html` | `https://zdopravy.cz/dustojne-zastavky-ukaznena-auta-na-zizkove-konci-posledni-letosni-velka-modernizace-tramvajove-trati-312525/` |
| `drbna.html` | `https://prazska.drbna.cz/spolecnost/909409-paprsek-zizkovske-veze-po-kritice-pres-svatky-vypnou.html` |
| `drbna-poll.html` | `https://prazska.drbna.cz/kultura/908584-ktera-mestska-cast-ma-nejkrasnejsi-vanocni-strom-hlasujte-v-ankete.html` |
| `mestemnakole.html` | `https://mestemnakole.cz/2026/06/rekonstrukce-namesti-jiriho-z-podebrad-je-hotova-co-prinesla-cyklodoprave/` |
| `aktualne.html` | `https://magazin.aktualne.cz/kontroverzni-vysilac-na-prazskem-zizkove-se-zacal-budovat-v/r~49d5e19ac84a11f0b589ac1f6b220ee8/` |
| `aktualne-lead.html` | `https://magazin.aktualne.cz/zizkovska-legenda-pres-dvacet-let-pece-v-panelaku-strudly-ktere-zna-cela-praha/r~aaa29702b4f80660793dfb85fabc9e22/` |

- [ ] **Step 3: Write failing tests** in `tests/test_content.py`. On fixtures, each with the `DROP` of its source:

```python
@pytest.mark.parametrize(
    ("name", "source", "lead", "ending", "junk"),
    [
        (
            "praha3-gallery",
            praha3,
            "Palác Akropolis hostil 5. prosince",
            "nadílku nedostaly.“",
            "fotografií",
        ),
        (
            "zdopravy",
            zdopravy,
            "Linky se až na jednu výjimku vracejí",
            None,
            "Putování městskou džunglí",
        ),
        (
            "drbna",
            drbna,
            "Laserový paprsek, který září z vrcholu",
            "riziko i pro noční hmyz.",
            "Jak hodnotíte",
        ),
        (
            "drbna",
            drbna,
            "Laserový paprsek, který září z vrcholu",
            None,
            "Mohutný laserový paprsek naštval",
        ),
        (
            "drbna-poll",
            drbna,
            "Vánoce se blíží a Pražská Drbna",
            None,
            "Související článek",
        ),
        (
            "mestemnakole",
            mestemnakole,
            "Po více než dvou letech stavebních prací",
            "málo pravděpodobné.",
            "Podpořte nás",
        ),
        (
            "aktualne",
            aktualne,
            "Futuristicky působící vysílač",
            "knize Žižkovská věž.",
            "Nejnovější články",
        ),
        (
            "aktualne-lead",
            aktualne,
            "Sláva žižkovských štrúdlů",
            "strudl-zizkov.cz",
            "preferovaný zdroj",
        ),
    ],
)
def test_extract_content(read_fixture, name, source, lead, ending, junk):
    content = extract_content(read_fixture(f"articles/{name}.html"), source.DROP)
    text = BeautifulSoup(content.text, "html.parser").get_text().strip()

    assert content.lead.startswith(lead)
    assert lead not in text
    assert "<h1" not in content.text
    assert junk not in text
    if ending:
        assert text.endswith(ending)
```

  `test_single_paragraph_is_lead` (`praha3-short`): the lead starts with `V sobotu 14. listopadu 2026`, `text == ""`.

  `test_lead_from_listing_is_kept` (`aktualne`, `lead="Pražané mu přezdívali"`): that is the lead, and the text still contains `Futuristicky působící vysílač`.

  `test_lead_from_listing_is_not_repeated` (`aktualne-lead`): the `lead` passed in is the one a call without `lead` returns; both calls return the same `Content`.

  On small inline pages (trafilatura skips very short ones, so make each paragraph a few sentences long), one test each: `<script>`, `onclick`, `style`, `class` don't get through, and `<a href="javascript:…">` keeps its text without the link; `<a href="https://…">` stays; an unknown tag such as `<a&nbsp; href="…">` keeps its text without the tag; `<table>`, `<ul>`, `<h2>`, `<strong>` stay; a page without any text raises `ValueError` with `No text`.

- [ ] **Step 4: Run** `uv run pytest tests/test_content.py -q`. Expected: fails, no module `p3news.content`.

- [ ] **Step 5: Add `DROP`** to the sources and to the `Source` protocol, where a comment says it's XPaths of elements which aren't part of the article:

```python
# praha3
DROP = ['//div[contains(@class, "detail-gallery")]']
# zdopravy
DROP = ['//blockquote[contains(@class, "wp-embedded-content")]']
# drbna
DROP = [
    '//*[@id="hodnoceni"]',
    '//a[contains(@class, "inline-rel")]',
    '//div[contains(@class, "poll")]',
]
# mestemnakole
DROP = ['//div[contains(@class, "donation")]']
# aktualne
DROP = [
    '//*[contains(@class, "e-web-aktualne-articles-timeline")]',
    '//*[contains(@class, "e-web-aktualne-articles-card")]',
    '//*[contains(@class, "e-web-aktualne-newsletters-box")]',
    '//*[contains(@class, "google-preferred-source-bar")]',
]
# novatrojka
DROP = []
```

  Don't shorten the ones of aktualne to `e-web-aktualne-articles-`, that drops the article itself. All but the one of zdopravy were tried on real pages; of that one only the class was checked.

- [ ] **Step 6: Implement `extract_content`:**
  1. `trafilatura.extract(page, output_format="html", include_comments=False, include_formatting=True, include_links=True, prune_xpath=list(drop))`. `None` raises `ValueError("No text on the page")`.
  2. Take the elements directly in `<body>`. If there's an `<h1>`, drop everything up to and including it (the title, and the category of Drbna before it). An `<h1>` anywhere else than first or second raises `ValueError`, and so does text directly in `<body>`: neither has been seen.
  3. Clean the elements: keep `p h2 h3 h4 h5 h6 ul ol li table tr td th blockquote strong b em i br a`, unwrap other tags, remove `script` and `style` with their contents, remove all attributes except for `href` of `a` starting with `http://` or `https://`, unwrap `a` without it, drop empty blocks. Nothing left raises `ValueError("No text on the page")`.
  4. With `lead` given, it is the lead, and the first paragraph is removed if it has the same text (compared with whitespace collapsed). Without it, the first element has to be a `<p>`, otherwise `ValueError`; its text with whitespace collapsed is the lead (`<br>` counts as a space), and it's removed.

- [ ] **Step 7: Run** `uv run pytest -q`, `uv run ruff check`, `uv run ruff format --check`. Expected: all pass.

- [ ] **Step 8: Commit** the explicit paths: `extract leads and texts from pages of articles`.

---

### Task 2: Render the pages

**Implementer:** cheap

**Files:**
- Create: `src/p3news/pages.py`, `src/p3news/templates/{base,index,article}.html`, `tests/test_pages.py`
- Modify: `src/p3news/models.py`, `tests/conftest.py`, `pyproject.toml`, `uv.lock`

**Interfaces:**
- Produces, in `models.py`: `class Story(Article)` with `lead: str`, `text: str` (HTML), `source_name: str`
- Produces, in `pages.py`: `article_path(story: Story) -> str`, `render_index(stories: list[Story]) -> str`, `render_article(story: Story) -> str`
- Produces, in `conftest.py`: fixture `create_story`, which works like `create_article` with the defaults `text="<p>Text a</p>"` (with the slug) and `source_name="Praha 3"`

- [ ] **Step 1:** `uv add jinja2`, add `Story` and the `create_story` fixture.

- [ ] **Step 2: Write failing tests** in `tests/test_pages.py`, reading the output with BeautifulSoup:
  - `test_article_path`: for the title `Požár na Žižkově` and the URL `https://example.com/a` it matches `r"articles/pozar-na-zizkove-[0-9a-f]{8}\.html"`.
  - `test_article_path_differs_for_same_titles`: same title, different URLs, different paths.
  - `test_article_path_of_long_title`: a title of 500 characters gives a path shorter than 120.
  - `test_index_lists_newest_first`: days 1, 3, 2 give `li` in the order 3, 2, 1; the first `li` has the text `3. 12. 2026`, the title in a link with `href == article_path(story)`, and the source name.
  - `test_dates_are_in_prague_time`: `2026-12-20T23:30:00+00:00` is shown as `21. 12. 2026`.
  - `test_article_page`: has the title in `h1`, the date, the lead, one `img` with the image URL, the text as HTML (`<p>Text a</p>`), a link to `story.url`, a link to `../index.html`.
  - `test_article_without_image`: no `img`.
  - `test_article_without_text`: `text=""` renders and has the lead.
  - `test_titles_and_leads_are_escaped`: `<b>&"` in both shows up as written, on both pages.
  - `test_pages_are_not_indexed`: both pages have `meta[name=robots]` with `noindex, nofollow`, `html[lang=cs]` and `meta[charset=utf-8]`.

- [ ] **Step 3: Run** `uv run pytest tests/test_pages.py -q`. Expected: fails, no module `p3news.pages`.

- [ ] **Step 4: Implement.** The path is `articles/{slug}-{hash}.html`, the slug by `slugify(title, max_length=80)`, the hash is the first 8 hex digits of SHA-256 of the URL. Jinja2 with `PackageLoader("p3news")`, `autoescape=True`, `StrictUndefined`; only `text` is marked `|safe`, because `extract_content` cleans it. Dates as `21. 12. 2026` in `Europe/Prague`. The title of the index is `P3news`, of an article `{title} — P3news`. The link to the source says `Zdroj: {source_name}`, the link back `Všechny články`. The image has an empty `alt`.

- [ ] **Step 5: Run** `uv run pytest -q`, `uv run ruff check`, `uv run ruff format --check`. Expected: all pass. Then `uv build -o "$(mktemp -d)"` and check with `unzip -l` that the wheel contains the templates.

- [ ] **Step 6: Commit** the explicit paths: `render HTML pages of articles`.

---

### Task 3: Publish the pages

**Implementer:** sonnet (changes over several modules and error handling)

**Files:**
- Modify: `src/p3news/cli.py`, `src/p3news/models.py`, `src/p3news/feed.py`, `src/p3news/sources/*.py`, `README.md`, `docs/issues/more-sources.md`
- Test: `tests/test_cli.py`, `tests/test_feed.py`, `tests/test_sources.py`

**Interfaces:**
- Consumes: `extract_content(page, drop, lead) -> Content`, `Source.DROP`, `Story`, `article_path`, `render_index`, `render_article`, `create_story`
- Produces: `NAME: str` in the `Source` protocol and every source: `Praha 3`, `Nová Trojka`, `Zdopravy.cz`, `Městem na kole`, `Pražská Drbna`, `Aktuálně.cz`
- Produces: `Article.lead: str | None = None`
- Produces, in `cli.py`: `fetch_stories(client, source: Source, articles: list[Article], wait: float) -> tuple[list[Story], list[str]]`, the second item being URLs of failed articles

- [ ] **Step 1: Change the tests of sources.** Remove assertions of `lead` everywhere except for `aktualne`, and `test_novatrojka_skips_empty_paragraphs`. `test_aktualne_gallery_has_no_lead` expects `None` instead of `""`.

- [ ] **Step 2: Change the tests of `build`.** `create_source` gets `NAME="Up"` and `DROP=[]`. The mock transport returns 404 for the host `down.example` and for the path `/broken`, `<html><body></body></html>` for `/empty`, and otherwise an article with `<h1>` and two paragraphs of a few sentences. New tests:
  - `test_build_writes_pages`: `index.html` is next to the feed and links to a file which exists and contains the second paragraph.
  - `test_build_takes_lead_from_text`: the summary in the feed is the first paragraph of the page, and so is `lead` in `articles.json`.
  - `test_build_leaves_out_broken_articles`, parametrized with `broken` and `empty`: next to an article which works, the exit code is 1, the output contains `Failed articles: https://example.com/broken` (or `/empty`), and the feed, the index and `articles.json` have only the one which works.
  - `test_build_writes_nothing_when_all_articles_fail`: exit code 1, the output names the URL, no feed and no index.

- [ ] **Step 3: Run** `uv run pytest -q`. Expected: the new and changed tests fail.

- [ ] **Step 4: Implement.**
  - Sources stop setting `lead`, except for `aktualne`, where galleries get `None`. Delete `parse_lead` of `novatrojka`.
  - `fetch_stories` downloads each article with `download`, sleeps `wait` after each request, and builds a `Story` from the article and `extract_content(page, source.DROP, article.lead)`. An exception is logged with `logger.exception` and the URL goes to the failed ones.
  - `build` calls it after `fetch_articles`, then `fetch_images` for the stories only. A failed image still fails the whole source, as now.
  - Next to the feed (`feed_path.parent`) write `index.html` and the page of each story at `article_path(story)`, in UTF-8. `articles.json` holds the stories; `post` keeps reading it as `list[Article]`, which ignores the extra fields.
  - `build_feed` takes `list[Story]`, its tests use `create_story`.
  - The final error joins what applies with `; `: `Failed sources: a, b` and `Failed articles: url, url`. Only if nothing failed and there are no articles, it stays `No articles found`.

- [ ] **Step 5: Update the docs.** `README.md`: add `[Website](https://honzajavorek.github.io/p3news/)` to the list of outputs at the top; `build` also writes the website to `site/`, and its pages tell search engines not to index them; a source module also has `NAME` and `DROP`, and sets `lead` only if the text of the article doesn't start with it. `more-sources.md`: the scraper of Nová Trojka no longer parses leads.

- [ ] **Step 6: Run** `uv run pytest -q`, `uv run ruff check`, `uv run ruff format --check`. Expected: all pass.

- [ ] **Step 7: Try it on real data:** `D=$(mktemp -d); uv run p3news build -o $D/site/p3news.xml -a $D/articles.json`. It downloads politely, so it takes a minute or two. Expected: exit code 0, as many files in `$D/site/articles` as entries in the feed, and no text contains `Jak hodnotíte`, `Podpořte nás` or `preferovaný zdroj`. Report any article that failed, with the reason.

- [ ] **Step 8: Commit** the explicit paths: `publish HTML pages with full texts`.

The workflow needs no change: it uploads the whole `site/` folder.
