# Add longer opinions of politicians from social media

What local politicians write on Facebook and Instagram matters to citizens, but it's locked inside walled gardens and a feed picked by an algorithm decides who sees it. Opinion pieces from praha3.cz and longer text posts from social media could make one section, "Názory", with a more complete view of what's happening in the district, who thinks what and who represents whom.

Found on 2027-01-01:

- The [list of council members](https://www.praha3.cz/samosprava/zastupitelstvo/zastupitele-v-obdobi-2026-2030) on praha3.cz has their roles and the lists they were elected for.
- The API of programydovoleb.cz (`ELECTION_URL` in `src/p3news/photos.py`) has social media accounts of 17 of the 35 members: 15 on Facebook, 15 on Instagram, 4 on LinkedIn. It has none for members elected for ODS and ANO, those have to be found by hand, otherwise the section would be lopsided.
- Facebook profiles of Vronský, Rut and Ptáček can be opened without logging in and present them as politicians. The others weren't checked.
- Meta's official access to public pages (Page Public Content Access) needs an app review and a verified business. Scrapers on Apify need neither: [Facebook posts](https://apify.com/apify/facebook-posts-scraper) cost $5 per 1,000, plus $2 with a filter by date. None was tried yet.
- On Bluesky, which has a free public API, a search for 8 of the members found likely accounts of Trunečka and Michalk Žaloudek.

To decide, best with a sample of real posts:

- What counts as a longer opinion, and how to leave out personal posts.
- Whether accounts which aren't clearly political should be included at all.
- Whether to publish full texts or an excerpt with a link.
- Whether the posts belong in the feed and on Mastodon too, or just on the website.

Proposed: sort by date, never by popularity, and make it visible which members we have no posts from.

Related: [opinion pieces](opinion-pieces.md), [reels](reels.md), [Facebook group](facebook-group.md).
