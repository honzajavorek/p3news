# Aggregate the Facebook group Praha 3 sousedská

[Praha 3 sousedská](https://www.facebook.com/groups/506908486783306/) is a group for neighbors run by the municipality. People without Facebook can't follow what's discussed there. p3news could show:

- what's trending,
- where officials of the city react,
- a summary of sentiment in the comments.

Found on 2027-01-01:

- Without logging in, the page shows the name and description of the group, but no posts. Whether the group is public wasn't confirmed, and scrapers only read public groups. Check this first.
- Meta closed its Groups API in 2024, so scraping is the only automated way.
- Apify's [Facebook Groups Scraper](https://apify.com/apify/facebook-groups-scraper) costs $5 per 1,000 posts, the [Facebook Comments Scraper](https://apify.com/apify/facebook-comments-scraper) $2.50 per 1,000 comments. Neither was tried yet.

To decide:

- What "trending" means. It should be a simple rule stated on the website, e.g. the most comments in the last week, so it isn't another opaque feed.
- How to recognize officials. Council members can be matched by name with the [list on praha3.cz](https://www.praha3.cz/samosprava/zastupitelstvo/zastupitele-v-obdobi-2026-2030), but namesakes are possible, and employees of the municipality aren't on it.
- How to summarize the comments and check the summaries. This would be the first use of an LLM in the project, with its own costs and mistakes.
- Privacy. Neighbors didn't agree to be republished. Proposed: publish only topics and summaries with links, and name only officials.

Related: [opinions from social media](social-opinions.md), [reels](reels.md).
