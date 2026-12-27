# Ideas for the design of the website

The design from 2026-12-27 is lean on purpose: one column for phones, one handwritten `style.css`, no JavaScript. Left out so far:

- **Dark mode.** The only colors are `--ink` and `--paper`, so it means a second pair of them. To decide: what an old newspaper looks like in the dark.
- **Desktop mode with multiple columns.** Larger screens now only get margins. The front page is where columns would help the most: the calendar is below all the news, so it takes a lot of scrolling to get to it. Zprávy and Kalendář could be next to each other.
- **Icons.** There are none, not even a favicon or an icon for the home screen of a phone.
- **Magic with [pretext](https://github.com/chenglou/pretext).** A JavaScript library which measures and lays out text without touching the DOM. It can give each line a different width, so text could flow around pictures and across columns like in a real newspaper ([demos](https://chenglou.me/pretext/)). It would be the first JavaScript on the website, and the text should stay readable without it. Not tried yet.

`.stylelintrc.json` forbids what the current design doesn't need, e.g. `@media`, `url()`, and `display` other than `block`. Dark mode and columns will probably need some of it, so loosen only the rules which get in the way.
