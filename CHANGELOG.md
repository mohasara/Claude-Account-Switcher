# Changelog

## v1.7.1 — 2026-12-15

- Verified with real accounts: switching between two Claude subscriptions works, and Claude Code reports the switched-to account with no login prompt.
- Fix: a routine token refresh (which nudges the login's end date by about a second) is no longer announced as "stored the new login". Only a real renewal, where the end date moves by hours or days, is reported. Both are still saved.

## v1.7.0 — 2026-12-09

- **`cswap install` offers tab completion.** It asks first (y/N), or you can pass `--completion` / `--no-completion`.
  - bash with `bash-completion`: adds a file to `~/.local/share/bash-completion/completions/` and doesn't edit `.bashrc`.
  - zsh, or bash without that package: adds 3 marked lines, only once, guarded so they stay silent if cswap is ever removed.
  - It never edits symlinked or read-only rc files, and never asks or edits without a terminal.
  - `cswap uninstall` removes exactly what was added.
- zsh completion no longer starts a second completion system when one is already running (Oh My Zsh etc.), keeping terminal startup fast.

## v1.6.0 — 2026-12-09

- **`cswap rename <old> <new>`** (alias `mv`) renames any saved account, including ones that aren't active.
- New aliases following common CLI conventions: `current` for `status` (like nvm), `delete` for `remove`.
- The repository is now named **Claude-Account-Switcher**. Old links redirect automatically.
- Linux conventions: `whoami` alias for `status`, `cswap list --names` (plain nicknames for scripts), and **tab completion** for bash and zsh via `cswap completion bash|zsh`.

## v1.5.0 — 2026-12-09

- **Account menu.** With three or more saved accounts, `cswap use` without a nickname shows a numbered menu (pick by number or name; Enter cancels). It's also used when the active login isn't one of your two saved accounts. Scripts without a terminal still get a clear error instead of a prompt.
- **`cswap use -`** goes back to the previous account, like `cd -` / `kubectx -`.

## v1.4.0 — 2026-12-09

- **`cswap use` without a nickname** switches to the other account when you have exactly two saved accounts (`cswap switch` works too). With more accounts, or when the active login isn't one of the two, it asks you to name the account instead of guessing.

## v1.3.0 — 2026-12-09

- **Automatic saving.** Every `cswap` command (`list`, `status`, `use` …) now stores the current login in its saved account by itself. After renewing a login with `/login` there's nothing more to do: `cswap list` shows the new end date right away. It only ever updates an account you already saved, never Claude's own files, and skips the update if Claude's login files disagree.
- New `cswap sync` command to do it explicitly.

## v1.2.0 — 2026-12-09

- **Login end dates.** Claude logins end on a fixed date, and using Claude does not extend them (per the official docs). `cswap list` now shows when each login ends, warns 5 days ahead, and prints exact renew steps. Switching to an ended login is allowed, with instructions to renew it.
- **More override warnings.** cswap now warns about everything Claude Code uses before the `/login` account, per the official precedence list: `CLAUDE_CODE_USE_BEDROCK/VERTEX/FOUNDRY`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, `apiKeyHelper` (user or managed settings) and `CLAUDE_CODE_OAUTH_TOKEN`.
- README: new "Alternatives" section comparing cswap with the official `CLAUDE_CONFIG_DIR` method, and new FAQ entries.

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
