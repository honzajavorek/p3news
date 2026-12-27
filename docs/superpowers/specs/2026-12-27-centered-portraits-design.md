# Centered portraits in pictures of opinion pieces

**Status:** approved on 2026-12-27

Replaces the section "The picture" of [the design of author photos](2026-12-27-author-photos-design.md). The rest of it still applies.

## Why

The photo of the author should be the main thing in the picture, not a small circle next to a generic silhouette.

## The picture

- If we have a photo of the author, the picture is the background of the generic one without the silhouette, and the photo in a circle in the middle.
- The background is green `#01643E`. The opposition has light diagonal stripes on it, the coalition has none, same as the pictures on praha3.cz.
- The picture is 600×337 px, the circle 240 px wide including an 8 px border in mint `#A4E7CD`. The circle used to be 156 px wide.
- No photo of the author: the picture stays as it is, linked from the source.
- The feed, the website and Mastodon have the same picture. Posts which are already on Mastodon don't change.

## Coalition or opposition

The name of the file at the end of the picture's URL says it: `nazory-koalice.jpg` or `nazory-opozice.jpg`. On 2026-12-27 all six opinion pieces on praha3.cz had one of the two. With any other name, the article is left out and the job fails at the end, same as with other errors in pictures.

## Approaches

1. **Draw the background** (chosen by Honza): a few lines of code, sharp stripes, and the original picture doesn't have to be downloaded.
2. Erase the silhouette from the downloaded picture: patching the stripes is fiddly and can leave seams. Covering the silhouette with the circle isn't possible, its shoulders are too wide.
3. Store two cleaned backgrounds in the repo: works, but adds files for something simple to draw.

## Known limits

Most photos are 83–140 px wide, because the originals are only 266×400 px. A 290 px circle was visibly blurry in a mockup, 240 px is a compromise. Bartko's photo (52 px) is blurry in any size.
