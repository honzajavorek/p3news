# Leftovers in packaging

**Severity:** low

- `poetry.lock` was last changed in June 2025. The project uses uv and `uv.lock` since September 2025, and the versions differ a lot (e.g. crawlee 0.6.12 and 1.11.6). Delete it.
- `--limit` in `src/p3news/__main__.py:47` is declared as `type=float`, while the function expects `int`.
- `requires-python` is limited to 3.13 "because of PyO3". Check whether that's still needed.
- The README doesn't say how to run the project, or that running it with a token posts publicly.
