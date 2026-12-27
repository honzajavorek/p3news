# Pages of articles disappear from the website

The website is built from scratch on every run, only from what the sources list at the moment. The page of an article stops existing (404) when:

- the article drops off the source's listing, or gets older than the source's `MAX_AGE`,
- the source fails in that run. The page comes back once the source works again.

Edited pictures of opinion pieces (`site/images/`) disappear together with their pages. The feed and the website link them there, so feed readers lose them. Posts on Mastodon keep their own copy.

Fixing it means keeping articles between runs. The same is needed for adding ulita.cz back, see [more-sources.md](more-sources.md).
