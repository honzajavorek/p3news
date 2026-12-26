# Some texts of articles aren't quite right

Seen on real pages on 2026-12-27:

- **Aktuálně.cz**, photo galleries written as articles (e.g. [this one](https://zpravy.aktualne.cz/domaci/foto-zizkovsky-tunel/r~0cba26769d8c11eea3c0ac1f6b220ee8/) from 2023): the whole text after the lead is the word "reklama" repeated. It comes from elements with classes like `advert__name`, which `DROP` doesn't list.
- **Praha 3**, a link button in its own paragraph is left out, so the sentence which introduces it dangles (["…jsou dostupné na"](https://www.praha3.cz/aktualne-z-trojky/zpravy/praha-nabidne-lidem-bez-domova-nocleh-teplo-i-zdravotni-pomoc-n846500.htm)). The `href` on that page is also broken.
