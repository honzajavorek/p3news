# Add a roll of reels by local politicians

Politicians in Praha 3 also inform citizens with short videos, which are only in Instagram's and Facebook's own feeds, picked by an algorithm. The website could have a roll of them, sorted by date.

Found on 2027-01-01:

- Accounts come from the same place and have the same gaps as in [opinions from social media](social-opinions.md).
- Apify's [Instagram Reel Scraper](https://apify.com/apify/instagram-reel-scraper) costs $2.60 per 1,000 reels. Transcripts are $0.048 per minute and downloads of videos $0.02 per MB. It wasn't tried yet.

To decide:

- How to show the videos. Direct links to files on Instagram are expected to expire (verify), so the options are:
  - a picture with the caption and a link to Instagram: the leanest, but leads back to the walled garden,
  - our own copies of the videos: no walled garden, but they take space and need a look at copyright,
  - Meta's embedded player: simple, but heavy, with tracking and JavaScript, which goes against the principles of the website in the README.
- Whether to add transcripts, so the reels can be read and searched.
- How to leave out personal videos.

Related: [opinions from social media](social-opinions.md), [Facebook group](facebook-group.md).
