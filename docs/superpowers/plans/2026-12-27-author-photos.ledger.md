# SDD ledger — plan: docs/superpowers/plans/2026-12-27-author-photos.md

## Pre-flight
| Tasks | Produces / consumes | Finding |
|---|---|---|
| 1-2 | add_portrait, read_photo / same signatures | ok |
| 1-4 | PHOTOS_PATH and photos dir / script writes there; both edit pyproject.toml, uv.lock | ok, sequential |
| 2-3 | Article.image_path / post_articles reads it | ok, build and post run in one CI job, so the files are on disk |
| 1 | tests vs geometry | checked, consistent |
| 2 | tests vs steps | ok |
| 3 | tests vs steps | ok |
| 4 | crop_box cases vs formula | checked, consistent |

Task 1: review of ce6d83e rejected (2 test gaps: shorter-side scaling unpinned, photo format unchecked). Label "cheap" noted as wrong; fix goes to implementer.
Task 1: complete (commits 3091677..363d2c4, review clean)
Task 2: complete (commits 363d2c4..d57b043, review clean)
Task 3: review of 5a450fb rejected (upload test does not check media id on the post or MIME type). Label "cheap" noted as wrong; fix goes to implementer.
Task 3: complete (commits d57b043..fa73f21, review clean)
Task 4: complete (commits fa73f21..598402b, review clean)
