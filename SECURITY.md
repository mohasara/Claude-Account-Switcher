# Security policy

## What cswap touches

| Path | Access |
|---|---|
| `~/.claude/.credentials.json` (or `$CLAUDE_CONFIG_DIR/.credentials.json`) | reads; on `use`/`undo`, replaces **only** the `claudeAiOauth` key |
| `~/.claude.json` (or `$CLAUDE_CONFIG_DIR/.claude.json`) | reads; on `use`/`undo`, replaces **only** the `oauthAccount` key |
| `~/.local/share/cswap/` (or `$XDG_DATA_HOME/cswap/`) | its own private store (folder `700`, files `600`) |
| `~/.local/bin/cswap` | only via `cswap install` / `uninstall` |
| `/proc` | reads process names, to detect running Claude Code |

cswap makes **no network connections**, runs no other programs, and never prints tokens.

## Reporting a vulnerability

Please **do not** open a public issue for security problems. Use GitHub's private
[Report a vulnerability](https://github.com/mohasara/claude-account-switcher/security/advisories/new)
form instead.

**Never paste real tokens or the contents of `.credentials.json` or the profiles in any report.**
