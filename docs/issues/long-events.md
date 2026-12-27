# All-day and multi-day events don't fit the calendar

The calendar is a plain list sorted by the day and time when events start. That works for events which take a few hours, but not for the longer ones. State on 2026-12-27:

- **Running events aren't listed.** Since commit `886ae40` everything that started before the day of the build is left out. An exhibition is there only until the day it opens, even if it's on for months. That day it hid "Are You There? – výstava na zahradě" (1. 10. – 31. 12.) and "Až spadnou zdi" (6. 11. – 4. 4.) at Atrium Žižkov, and "POLOLETNÍ KURZ | Baletní škola Sylvy Šafkové" (26. 11. – 28. 1.) at KC Vozovna. Before that they stayed at the top of the list with old dates until they ended.
- **Ranges of days mean different things.** Atrium Žižkov and KC Vozovna write exhibitions, regular courses and series of lessons the same way, e.g. "26. 11. 26 — 28. 1. 27". The ballet course is only on Mondays and Thursdays. "Kurz fermentace – čtyřdílný kurz" (6. 1. – 7. 4.) is four lessons, which are listed separately as well, so the course is there twice.
- **Events without a time look like all-day ones.** `Event` can't tell "all day" from "the source doesn't say when". Both have `starts_at=None`, are shown without a time and sorted before everything else that day. In the current data these are only the ranges of days from Atrium Žižkov and KC Vozovna. Opening hours of the exhibitions aren't in the lists.
- **Events over midnight count as multi-day.** "Pyžámkový večírek" at Nová Trojka (18:00 – 9:30) is an ordinary evening event, unlike "Lyžáček pro nejmenší" of Ulita, which takes five days (11. 1. – 15. 1.).

## To decide

- Whether to list running events at all. One option is a separate section, e.g. "Právě probíhá", sorted by the day they end, so that they don't push down what's on today.
- Whether courses belong there too, or only exhibitions. Both websites have categories of events (e.g. "Výstava"), and the category is also in URLs of the events (`/predstaveni/vystava/…`), which could tell them apart. Not checked on all events.
- Whether to leave out a whole course if its lessons are listed separately.
