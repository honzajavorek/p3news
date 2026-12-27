# Events of Ulita have no times

The list at <https://www.ulita.cz/akce>, which `src/p3news/calendars/ulita.py` parses, has only dates. Until 2026-12-27 most of the events were taken from the calendar of Praha 3, which has the times. Now events of Praha 3 are ignored at venues which have their own calendar, so all events of Ulita are listed without a time (37 in the 30 days from 2026-12-27).

Pages of the events do have the times, under "Termín konání", e.g. "04.01.2027 18:30 – 19:30" (checked on three of them). Getting them needs one more request per event and a calendar which can download more than the pages with lists. Not checked: how the pages of events which last several days look, e.g. "Keramická dílna STŘEVÍC".
