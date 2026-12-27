# SDD ledger — plan: docs/superpowers/plans/2026-12-27-html-pages.md
Spec: docs/superpowers/specs/2026-12-27-html-pages-design.md
Work on main (local mode). Ruling: plan status "waiting for approval" is approved — Honza said "do the plan" — costs a revert if wrong.

## Pre-flight
| Pair/task | Checked | Found |
|---|---|---|
| T1/T2 | pyproject.toml, uv.lock | sequential additions, ok |
| T1/T3 | sources, Source protocol: DROP then NAME; extract_content signature | ok |
| T2/T3 | Story, render functions; Article.lead becomes str or None, Story.lead stays str | ok |
| T3/post | articles.json | dumping Story via list[Article] would drop fields, see ruling |
| T1 self | tests vs code | ok |
| T2 self | tests vs code | ok |
| T3 self | "articles.json holds the stories" vs ARTICLES adapter | see ruling |
Ruling: T3 dumps articles.json with TypeAdapter(list[Story]), post keeps reading list[Article] — the plan says it holds the stories — small fix if wrong.
Task 1: fix round 1/5 dispatched and done (commits b956000..ab4cf89)
Task 1: complete (commits 0096cb9..ab4cf89, review clean)
Task 2: review rejected implementer-cheap work (wrong label), fix goes to implementer
Task 2: complete (commits dcb8795..0ff0c58, review clean)
Task 3: complete (commits 0ff0c58..30c6cc1, review clean)
Final review: approved; clean() hardening b913a68 approved; feed alternate link filed as an issue
