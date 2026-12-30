# Praha 3 news from Munipolis

Include public news from [the Praha 3 noticeboard](https://praha3.munipolis.cz/) in the same site, Atom feed and posting queue as existing sources. Keep the original public link, publication time in Prague, title and optional picture. Use a meaningful lead and publish the remaining sanitized text once. Keep the existing 30-day archive cutoff and limit the query to news. Calendar events are outside this source.

On 30 December 2026 the board identified account 2484. Its public guest session and timeline returned 50 news items going back to August, ten within 30 days. All had HTML, 43 had images and 41 opened with a separate Czech greeting. Use the timeline directly to avoid extracting navigation from the JavaScript detail page. Fetch the anonymous token afresh and send it only to the timeline API. Never persist or log it.

Keep other sources working on failure and report the failure through the existing build mechanism. Preserve the normal article and image failure isolation. Verify with offline tests and a live build without posting.
