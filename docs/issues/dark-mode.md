# Dark mode

The website is only light. The only colors in `style.css` are `--ink` and `--paper`, so dark mode means a second pair of them. To decide: what an old newspaper looks like in the dark.

`.stylelintrc.json` forbids `@media` and any function except for `var()` and `grayscale()`, so either `@media (prefers-color-scheme: dark)` or `light-dark()` has to be allowed first.
