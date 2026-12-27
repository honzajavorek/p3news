# Some texts of articles aren't quite right

Seen on real pages on 2026-12-27:

- **Praha 3**, a link button in its own paragraph is left out, so the sentence which introduces it dangles (["…jsou dostupné na"](https://www.praha3.cz/aktualne-z-trojky/zpravy/praha-nabidne-lidem-bez-domova-nocleh-teplo-i-zdravotni-pomoc-n846500.htm)). The `href` on that page is also broken.

The link paragraph: trafilatura drops it for consisting only of a link. It was the only one in the 20 articles listed on 2026-12-27. Unwrapping the `a.btn` before extraction keeps its text (`favor_recall` doesn't).
