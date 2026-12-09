# Changelog

## v1.0.0 — 2026-12-09

First release. Licensed under the GNU GPL v3.

- `save`, `use`, `list`, `status`, `remove`, `undo`, `install`, `uninstall`, `help`, `version`
- Any number of accounts, with nicknames
- Swaps only `claudeAiOauth` and `oauthAccount`; everything else stays shared
- Refreshes the saved copy of the current account on every switch
- Refuses while Claude Code is running, when the current login is unsaved, or when the target login has expired
- Atomic writes with read-back verification and rollback; private permissions; no symlinks; no network; never prints tokens
