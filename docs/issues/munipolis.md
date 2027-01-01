# Re-enable Munipolis in the daily build

Testing confirmed that Munipolis blocks the GitHub Actions runner’s IP address and returns HTTP 403. We have no proxy, so leaving the source enabled would fail the daily build every day. Local and scheduled builds share the same source list and both skip Munipolis.

Once a proxy is available or the block is lifted, verify that the runner can fetch a guest token and the Praha 3 timeline. Restore `munipolis` in `SOURCES`, remove the disabled-source test and update the README.
