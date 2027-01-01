# Calendar of events on the website

**Status:** built right away on Honza's request on 2026-12-27, without a separate approval of this document

## What gets published

The index has two sections, "Zprávy" with the articles and "Kalendář" with events from the next 30 days, the soonest first. It's a plain list with the date, time, title linking to the source, place and name of the source. Whatever the source doesn't tell is left out. Nothing that started before the day of the build is there, not even events which still last, e.g. exhibitions. They are there only until the day they start. Later sessions of an event stay. Events don't get to the feed or to Mastodon.

## Sources

- **Praha 3**, a page per week. The website loads it from `/ajax/`, which `robots.txt` disallows. The town hall allowed Honza to use it.
- **Ulita**, all events on one page, but only with the first and the last day. Times are on the pages of the events, so each one which hasn't ended yet gets downloaded. If an event has several sessions, e.g. a workshop on two Sundays, each of them is listed separately. The ones without a date are skipped.
- **Nová Trojka**, all events on one page, with dates written by hand. On 2026-12-27 two of 18 had the previous year by mistake. If the written date has passed and its day of the week only fits the following year, the year is corrected.
- **Atrium Žižkov** and **KC Vozovna**, all events on one page, without the times when they end. Both websites have the same template, so they share a parser. Exhibitions and courses have just the first and the last day, without a time. Days with a time have no year if it's the current one.

## Duplicates

Praha 3 lists many events of the others as well, with the venue at the end of the title. Honza's rule: if we have a calendar of an institution, only that one counts and events of Praha 3 at its venues are ignored. That's so even if Praha 3 has an event or a time which the institution doesn't have, or if the calendar of the institution can't be downloaded. Institutions without their own calendar here, like Kino Aero, stay in through Praha 3.

A calendar can list the same event twice by mistake, under two URLs. On 2026-12-27 Praha 3 did it with one of 170. Only the first one stays if everything but the URL is the same. Events which repeat on other days or at other times all stay.

## Errors

An event which can't be parsed, or whose page can't be downloaded, is left out, a calendar which can't be downloaded as well. The rest is published and the job fails at the end, same as with articles.

## Approaches

1. **Events separate from articles, in `src/p3news/calendars/`** (chosen): they have start and end times and no full text, and nothing about the feed or the bot has to change.
2. Events as articles with extra fields: less code, but everything which works with articles would need to tell them apart.
