# Headings can get lost from texts of articles

trafilatura can silently drop all headings inside an article. `extract_content` works around it by wrapping pages which have neither `<article>` nor `<main>` in `<article>` (seen on Městem na kole). A page with one of them which isn't around the text could still lose headings. Not seen so far. Wrapping every page pulled sidebars and footers into texts of Praha 3 and Drbna.
