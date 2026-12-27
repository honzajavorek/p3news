# Photos of authors in pictures of opinion pieces

**Status:** approved on 2026-12-27

## Why

Opinion pieces on praha3.cz have one of two generic pictures, for the coalition or the opposition. Readers should see at a glance who wrote the piece.

## The picture

Replaced by [centered portraits](2026-12-27-centered-portraits-design.md).

- The article keeps its picture. If we have a photo of the author, it's drawn over the picture in a circle in the bottom right corner.
- For a picture of 600×337 px, which is what praha3.cz has: the circle is 156 px wide including a 10 px border, 20 px from the right and bottom edges. For other sizes, everything scales with the shorter side of the picture divided by 337.
- The border is light mint `#A4E7CD`, the color of lines in both generic pictures. White got lost next to white backgrounds of the photos, dark green next to the picture of the coalition.
- The result is WebP of the same size as the original picture.
- No photo of the author: the picture stays as it is, linked from the source, and the build logs whose photo is missing.

## Where it gets published

- `build` saves the pictures to `site/images/`, named like the page of the article. The feed and the website link them at `https://honzajavorek.github.io/p3news/images/…`.
- Posting to Mastodon runs before the website is deployed, so the bot uploads the picture from the disk. `articles.json` says where it is.
- Posts which are already on Mastodon don't change.

## The photos

- `src/p3news/photos/<slug of the name>.webp`, e.g. `jana-valova.webp`: a square cropped to the face, not enlarged. All of them take about 80 kB.
- `scripts/update_photos.py` gets the elected members of the Praha 3 council from the JSON API of [programydovoleb.cz](https://programydovoleb.cz/), downloads their photos, crops them and saves them. Honza runs it by hand. It adds new photos and overwrites existing ones with what's on the site, but never deletes any.
- On 2026-12-27 the site has photos of 25 out of 35 members. Photos of Bellu, Hoffmann, Nekola and Papež were downloaded by hand from [odspraha3.cz](https://odspraha3.cz/), this isn't automated.
- Honza knows the people behind programydovoleb.cz, no need to ask them about using the photos.

## Errors

- The picture of an opinion piece can't be downloaded or edited: the article is left out of everything in that run, the rest is published, and the job fails at the end, same as when its page can't be downloaded.
- No face in a photo, or data in an unknown format: the script fails.

## Not now

- Party of the author in the picture.
- Photos of the remaining members: Traub, Patočková, Šobrová, Plášek, Ille, Sláma.
- A better photo of Bartko. His face is only 52 px wide in the current one, so it's blurry.

## Approaches

1. **Draw the circle in `build`** (chosen by Honza): the feed, the website and Mastodon all have the same picture.
2. Draw it only when posting to Mastodon: simpler, but the feed and the website would keep the generic picture.

For cropping: OpenCV's Haar cascade found the right face in all 29 photos, if the largest detected face is taken. OpenCV is only needed by the script. Version 5 no longer has this detector, 4.14 works on Python 3.15.

## Left to the builder

Names of modules and functions. Drawing and parsing are pure functions with tests.
