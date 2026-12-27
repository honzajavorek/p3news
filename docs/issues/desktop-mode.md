# Desktop mode with multiple columns

The website is one column for phones, larger screens only get margins. The front page is where columns would help the most: the calendar is below all the news, so it takes a lot of scrolling to get to it. Zprávy and Kalendář could be next to each other.

`.stylelintrc.json` forbids `@media` and `display` other than `block`, so loosen only what the columns need. The layout for phones should stay the default one.
