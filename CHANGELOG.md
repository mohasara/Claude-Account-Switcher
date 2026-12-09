# Changelog

## v1.1.0 — 2026-12-09

- Plan names follow Claude's current naming: **Pro, Max, Ultra** (Max 20x is now Ultra). cswap shows the plan name Claude itself reports, so future renames appear automatically; older Claude Code versions fall back to the raw plan fields.
- `cswap status` and `cswap use` now also show the plan.

## v1.0.0 — 2026-12-09

First release. Licensed under the GNU GPL v3.

- `save`, `use`, `list`, `status`, `remove`, `undo`, `install`, `uninstall`, `help`, `version`
- Any number of accounts, with nicknames
- Swaps only `claudeAiOauth` and `oauthAccount`; everything else stays shared
- Refreshes the saved copy of the current account on every switch
- Refuses while Claude Code is running, when the current login is unsaved, or when the target login has expired
- Atomic writes with read-back verification and rollback; private permissions; no symlinks; no network; never prints tokens
