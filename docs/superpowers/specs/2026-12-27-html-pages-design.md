# HTML pages with full texts of articles

**Status:** approved on 2026-12-27

## Why

A proof of concept of a local news aggregator. Next to the Atom feed, publish a plain website where the articles can be read. Full texts are needed because a possible next step is translating them with DeepL.

## What gets published

- `site/index.html`: [events](2026-12-27-calendar-design.md) and `<ul>` of all articles from the newest, each `<li>` has the date, the title linking to the detail page, and the name of the source.
- `site/a/<slug of the source>/<slug of the title>-<short hash of the source URL>.html`: title, date, lead, one picture, text, link to the source. No picture if the article doesn't have any.
- Plain HTML in Czech, no CSS or JavaScript. Pictures are linked from the source, not copied.
- `<meta name="robots" content="noindex, nofollow">` on every page.

## Texts

- `build` downloads the page of each article and [trafilatura](https://github.com/adbar/trafilatura) extracts the text as simple HTML, so headings, lists and tables survive. DeepL can translate HTML.
- A source can list XPaths of elements to drop before the extraction (trafilatura's `prune_xpath`). Needed for Drbna (rating, teasers of other articles, category), Městem na kole (plea for donations) and Aktuálně.cz (unrelated teaser at the end).
- The title is removed from the start of the text.
- **The lead is the first paragraph of the text**, and it's removed from the text. Sources stop parsing leads, except for Aktuálně.cz. An article with a single paragraph has a lead and no further text.
- Aktuálně.cz keeps parsing the lead from the listing, because the extracted text doesn't contain it. If the text does start with it, it's removed from the text. Articles there without a lead get the first paragraph.

Checked on real pages on 2026-12-27, whether the text starts with the lead which the source gives in its listing (after the title and category):

| Source | Yes | No | Has no lead in the listing |
|---|---|---|---|
| Praha 3 | 19 | 0 | 1 |
| Drbna | 5 | 0 | 0 |
| Zdopravy | 1 | 0 | 0 |
| Městem na kole | 8 | 0 | 0 |
| Aktuálně.cz | 1 | 6 | 1 |

## Errors

- The page of an article can't be downloaded, or has no text: the article is left out of everything in that run, the rest is published, and the job fails at the end so that it's visible.
- A failure of a whole source works as it does today.

## What changes elsewhere

- The feed's `summary` is the new lead. Leads of Praha 3 and Městem na kole will no longer be cut off with "…".
- The bot's posts don't use the lead, so they stay the same.
- `build` makes one more request per article, about 30 a day, with the same wait between requests.

## Not now

- `robots.txt`, translations, design of the website.
- Keeping pages of old articles: [disappearing-pages.md](../../issues/disappearing-pages.md).
- Opinion pieces by politicians: [opinion-pieces.md](../../issues/opinion-pieces.md).

## Approaches

1. **trafilatura with a short list of elements to drop per source** (chosen by Honza): clean texts, little to maintain.
2. trafilatura alone: nothing to maintain, but the leftovers would stay in the texts and in the translations.
3. Mozilla's Readability: would need Node in the build. Not tested. Its Python port doesn't support Python 3.15 in its latest release.

## Left to the builder

The exact XPaths, templating (Jinja2 suggested), names of modules. Parsing and rendering are pure functions with tests on saved pages.
