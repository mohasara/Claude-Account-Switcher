<div align="center">

# 🔀 cswap: Claude Code account switcher

**Switch between multiple Claude Code accounts with one command, without logging in again each time.**

[![Download cswap](https://img.shields.io/badge/⬇_Download-cswap-D97757?style=for-the-badge)](https://github.com/mohasara/Claude-Account-Switcher/releases/latest/download/cswap)

[![Tests](https://github.com/mohasara/Claude-Account-Switcher/actions/workflows/tests.yml/badge.svg)](https://github.com/mohasara/Claude-Account-Switcher/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/mohasara/Claude-Account-Switcher?color=blue)](https://github.com/mohasara/Claude-Account-Switcher/releases/latest)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20WSL-lightgrey?logo=linux&logoColor=white)
![No network](https://img.shields.io/badge/network-none-success)

</div>

```console
$ cswap list
  NAME      EMAIL                              PLAN       LOGIN ENDS IN
★ personal  me@example.com                     Pro        29 days
  work      me@company.com                     Ultra      27 days

$ cswap use work
✔ switched to 'work' (me@company.com, Ultra). Now start Claude: claude
```

> **Status: early release.** It's covered by an automated test suite (fake accounts, fake home folder). Testing on real accounts is in progress. If something doesn't work for you, `cswap undo` or a normal `/login` always gets you back. Please [open an issue](https://github.com/mohasara/Claude-Account-Switcher/issues).

---

## Contents

- [Why](#why)
- [Features](#features)
- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Commands](#commands)
- [How it works](#how-it-works)
- [Security](#security)
- [FAQ and troubleshooting](#faq-and-troubleshooting)
- [Alternatives](#alternatives)
- [Uninstall](#uninstall)
- [Development](#development)
- [Terms and disclaimer](#terms-and-disclaimer)
- [License](#license)

---

## Why

If you use more than one Claude account in Claude Code (for example a personal one and a work one), changing accounts means `/login`, waiting for an email, and clicking a link, again and again.

**cswap** keeps a saved copy of each account's login under a nickname you choose. Switching is one command. Your sessions, history, settings, plugins and connector logins stay exactly the same, because only the login itself is swapped.

## Features

- 👥 **Any number of accounts**, each with your own nickname (`work`, `personal`, `client-x` …)
- ⚡ **One command to switch**: `cswap use work`, or just `cswap use` to flip between two accounts (or pick from a menu), and `cswap use -` for the previous one
- 🗂️ **Everything else stays shared**: sessions, history, `CLAUDE.md`, settings, MCP/connector logins
- 🔄 **Saves new logins by itself**: when Claude refreshes its tokens or you renew a login with `/login`, cswap stores the newest copy automatically, on every `cswap` command
- ⏰ **Shows when each login ends** and tells you how to renew it before it does
- 🏷️ **Current plan names**: Pro, Max, Ultra, as Claude reports them
- 🛡️ **Safe by design**: atomic writes, refuses to run while Claude is open, private file permissions, never prints a token
- 🌐 **No network access at all**: it only rearranges files on your own computer
- 📦 **One file**, Python standard library only, nothing to `pip install`
- ↩️ **`cswap undo`** to go back to the previous login
- ❓ **Built-in help**: `cswap help`, `cswap <command> -h`
- 🐧 **Feels like Linux**: `ls`, `mv`, `rm`, `whoami` aliases, `--names` output for scripts, and tab completion for bash and zsh

## Requirements

- **Linux** or **Windows via WSL**
- **Python 3.8+** (already installed on almost every Linux system)
- **Claude Code**, logged in with a Claude account (Pro, Max, Ultra, Team …)

> macOS is not supported yet: there Claude Code keeps the login in the encrypted Keychain instead of a file.

## Install

### Option 1: one line (recommended)

```bash
mkdir -p ~/.local/bin && curl -fsSL https://github.com/mohasara/Claude-Account-Switcher/releases/latest/download/cswap -o ~/.local/bin/cswap && chmod +x ~/.local/bin/cswap
```

This only **downloads** the file, it doesn't run anything. You can open `~/.local/bin/cswap` and read it before using it.

### Option 2: download button

Click **[⬇ Download cswap](https://github.com/mohasara/Claude-Account-Switcher/releases/latest/download/cswap)**, then:

```bash
cd ~/Downloads
chmod +x cswap
./cswap install      # copies it to ~/.local/bin/cswap
```

### Option 3: git clone

```bash
git clone https://github.com/mohasara/Claude-Account-Switcher.git
cd Claude-Account-Switcher
./cswap install
```

### Verify the download (optional)

Each release has a `SHA256SUMS` file:

```bash
cd ~/.local/bin && curl -fsSL https://github.com/mohasara/Claude-Account-Switcher/releases/latest/download/SHA256SUMS | sha256sum -c -
```

> **`cswap: command not found`?** `~/.local/bin` is not on your PATH. Add this line to `~/.bashrc` or `~/.zshrc` and open a new terminal:
> ```bash
> export PATH="$HOME/.local/bin:$PATH"
> ```

### Tab completion

Let `<Tab>` complete commands and your account nicknames (`cswap sw<Tab>` → `cswap switch`, `cswap use w<Tab>` → `cswap use work`).

`cswap install` **asks** whether to turn it on (bash and zsh). Say yes, open a new terminal, and it works. You can also run `cswap install --completion` to turn it on without the question, or `cswap install --no-completion` to never be asked.

What it changes, and how it stays safe:

- **bash** with the usual `bash-completion` package: it adds one file to `~/.local/share/bash-completion/completions/`, and `~/.bashrc` isn't touched.
- **zsh** (or bash without that package): it adds 3 clearly marked lines to `~/.zshrc` / `~/.bashrc`.
  - They're added only once, however often you run `install`.
  - They're guarded, so if cswap is ever deleted they do nothing and print nothing.
  - On zsh they don't start a second completion system when Oh My Zsh or similar already runs one, so terminal startup stays fast.
- It **never** edits a settings file that is a symbolic link (managed dotfiles) or read-only. It shows the line to add yourself instead.
- It never asks or edits anything when there's no terminal (scripts).
- `cswap uninstall` removes exactly what was added and nothing else.

Prefer to do it by hand? Add the line yourself:

```bash
echo 'eval "$(cswap completion zsh)"'  >> ~/.zshrc    # zsh
echo 'eval "$(cswap completion bash)"' >> ~/.bashrc   # bash
```

## Quick start

You do this **once** per account:

```bash
# 1. You're logged in to Claude Code with your first account. Exit Claude, then:
cswap save personal

# 2. Start Claude, type /login, sign in with your second account, exit Claude, then:
cswap save work

# 3. (optional) more accounts: /login again → exit → cswap save <nickname>
```

> ⚠️ Use **`/login`** to sign in to another account, **not `/logout`**. `/logout` deletes all stored credentials, including your connector logins, and may invalidate the saved login.

From then on, switching takes one command:

```bash
# exit every Claude Code session first, then:
cswap use work
claude
```

Have exactly two accounts? Then you don't even need the name. `cswap use` on its own switches to the other one:

```bash
cswap use     # personal → work, run it again: work → personal
```

With three or more accounts, `cswap use` shows a menu (pick by number or name, Enter cancels), and `cswap use -` jumps back to the account you used before, like `cd -`. This works the same way as `gh auth switch` and `kubectx -`.

## Commands

| Command | What it does |
|---|---|
| `cswap` | Show the active account and a hint |
| `cswap save <nickname>` | Save the account that is logged in now (alias: `add`) |
| `cswap use <nickname>` | Switch to a saved account (alias: `switch`) |
| `cswap use` | **Two** saved accounts: flip to the other one. **More**: pick from a menu |
| `cswap use -` | Go back to the previous account (like `cd -`) |
| `cswap list` | List saved accounts, ★ = active, with how long each login stays valid (alias: `ls`) |
| `cswap status` | Show the active account and its plan, and whether Claude is running (aliases: `current`, `whoami`) |
| `cswap sync` | Store the current login in its saved account right now (normally automatic) |
| `cswap list --names` | Only the nicknames, one per line (for scripts) |
| `cswap completion bash\|zsh` | Print a tab-completion script (see [Tab completion](#tab-completion)) |
| `cswap rename <old> <new>` | Rename a saved account, active or not (alias: `mv`) |
| `cswap remove <nickname>` | Delete a saved account; the live login is not touched (aliases: `rm`, `delete`) |
| `cswap undo` | Go back to the login that was active before the last switch (run it twice to toggle) |
| `cswap install` | Copy cswap to `~/.local/bin`, and ask whether to turn on tab completion (`--completion` / `--no-completion` to skip the question) |
| `cswap uninstall [--purge]` | Remove it from `~/.local/bin`, plus the tab completion it set up (`--purge` also deletes saved accounts) |
| `cswap help [command]` | Help (or `cswap <command> -h`) |
| `cswap version` | Show the version |

**Flags**

| Flag | Used with | Meaning |
|---|---|---|
| `-f`, `--force` | `save` | Overwrite a nickname that currently holds a *different* account |
| `-f`, `--force` | `use`, `undo` | Skip safety checks (Claude running, current login not saved). Use only if you're sure. |
| `-y`, `--yes` | `remove`, `uninstall --purge` | Don't ask for confirmation |
| `-h`, `--help` | everywhere | Help |
| `-V`, `--version` | `cswap` | Show the version |

Nicknames: 1–32 characters, letters, digits, `-` and `_`.

**Environment variables.** cswap respects `CLAUDE_CONFIG_DIR` (custom Claude config folder) and `XDG_DATA_HOME` (where saved accounts are stored). It honours `NO_COLOR`.

## How it works

Claude Code (on Linux) keeps your login in two files. cswap changes **one key in each**, and nothing else:

| File | Key cswap swaps | Left untouched |
|---|---|---|
| `~/.claude/.credentials.json` | `claudeAiOauth` (the login tokens) | `mcpOAuth` (connector logins) and everything else |
| `~/.claude.json` | `oauthAccount` (email, plan, organization) | settings, projects, history and everything else |

```text
cswap use work
   │
   ├─ 1. lock (no two cswap runs at once)
   ├─ 2. Claude running?  ──yes──▶ stop, nothing changed
   ├─ 3. save the newest tokens of the current account into its profile
   │      (current account not saved? ──▶ stop, so it's never lost)
   ├─ 4. keep one backup of the current login (for `cswap undo`)
   ├─ 5. write the new login: temp file → fsync → atomic rename → verify
   └─ 6. ✔ switched, start `claude`
```

Saved accounts live in **`~/.local/share/cswap/`**:

```text
~/.local/share/cswap/            (folder 700: only you)
├── profiles/
│   ├── personal.json            (file 600: only you)
│   └── work.json
└── backups/last.json            (one backup, used by `cswap undo`)
```

Each profile contains only the two keys above and the time it was saved. Your connector tokens are never copied.

## Security

cswap handles login tokens, so it was written to be careful with them:

- **Private files.** Everything it creates is readable only by you (folders `700`, files `600`). If permissions become too loose, it tightens them. If a file belongs to another user, it refuses.
- **No symlink tricks.** It refuses to read or write login files through symbolic links.
- **Tokens are never printed.** Not in output, not in error messages, never as command-line arguments (so they can't show up in `ps`).
- **No network code at all.** The script never connects anywhere. It's one short file, so you can check this yourself.
- **Nothing in the repo.** Saved logins are never kept in this repository's folder, and `.gitignore` blocks `*.json` as an extra guard.
- **Minimum copies.** Only the Claude login is copied, never your connector tokens, and only **one** backup is kept.
- **Safe writes.** Atomic replace with a read-back check. If anything fails, the other file is rolled back, and if a file changes while cswap is working, it aborts.

**What it can't protect against.** The saved logins get the *same* protection as Claude Code's own `~/.claude/.credentials.json`: other users on the machine can't read them, but **any program running as you can**, just like Claude's own file. Keep your user account secure, and **never share or upload** the files in `~/.local/share/cswap`. Anthropic's terms forbid sharing your account login with anyone. Deleted files may still exist in filesystem snapshots or backups (btrfs/ZFS snapshots, Time Machine-style backups).

Found a security problem? See [SECURITY.md](SECURITY.md).

## FAQ and troubleshooting

<details>
<summary><b>"Claude Code is running … exit it first"</b></summary>

A running Claude session keeps the login in memory and writes it back to disk, which would undo the switch. Exit **every** Claude Code session (all terminals, IDE extensions), then run `cswap use` again. `cswap status` shows the PIDs it found. Also close any text editor that has `~/.claude.json` open.
</details>

<details>
<summary><b>"the account logged in now … is not saved"</b></summary>

cswap won't switch away from a login it doesn't have a copy of, because that login would be lost. Run `cswap save <nickname>` first.
</details>

<details>
<summary><b>When does a login end, and how do I renew it?</b></summary>

Every claude.ai login ends on a fixed date, about a month after you logged in. Per the [Claude Code docs](https://code.claude.com/docs/en/authentication): *"Using Claude Code doesn't extend the login."* `cswap list` shows how long each saved login has left, and warns you 5 days before one ends.

To renew one (it works even after it has ended):

```bash
cswap use work      # switch to it (exit Claude first)
claude              # then type /login and sign in with that SAME account, then exit
```

That's all. cswap notices the new login and stores it under the same nickname automatically, the next time you run any `cswap` command (for example `cswap list`, which then shows the new end date).
</details>

<details>
<summary><b>Will I lose my sessions / history / settings when I switch?</b></summary>

No. They're stored separately from the login and stay exactly as they are. Both accounts see the same history and `claude --resume` list.
</details>

<details>
<summary><b>I logged in with <code>/login</code> manually instead of <code>cswap use</code>. Is that a problem?</b></summary>

Mostly fine. If you `/login` into an account that's already saved, cswap stores the new login automatically the next time you run any `cswap` command. If it's a new account, `cswap status` reminds you to give it a nickname with `cswap save`. The only catch: the account you **left** may not have its very newest tokens stored. Running any `cswap` command (for example `cswap list`) before a manual `/login` avoids that, and `cswap use` always does it for you.
</details>

<details>
<summary><b>Switching has no effect: Claude still uses another login or an API key</b></summary>

Claude Code uses these **before** your `/login` account ([official precedence list](https://code.claude.com/docs/en/authentication)): `CLAUDE_CODE_USE_BEDROCK` / `CLAUDE_CODE_USE_VERTEX` / `CLAUDE_CODE_USE_FOUNDRY`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, an `apiKeyHelper` setting, and `CLAUDE_CODE_OAUTH_TOKEN`. While any of them is set, switching accounts has no effect. cswap warns you when it finds one. You can also check with `claude auth status`.
</details>

<details>
<summary><b>Claude asks about a "different account" when I resume a conversation</b></summary>

Newer Claude Code versions ask before continuing a conversation that was started on another account or organization. That's expected after a switch. Pick the option that suits you, for example continuing in a copy.
</details>

<details>
<summary><b>Does it work with <code>CLAUDE_CONFIG_DIR</code>?</b></summary>

Yes. Per the [Claude Code docs](https://code.claude.com/docs/en/claude-directory), `CLAUDE_CONFIG_DIR` moves both the credentials and `.claude.json` into that folder, and cswap looks for them there.
</details>

<details>
<summary><b>macOS / Windows?</b></summary>

Windows: use it inside **WSL**. macOS: not supported yet (the login is in the Keychain). Pull requests are welcome.
</details>

<details>
<summary><b>Something went wrong. How do I get back?</b></summary>

`cswap undo` restores the previous login. If all else fails, `/login` in Claude Code always works.
</details>

## Alternatives

Claude Code has an [official way to use several accounts](https://code.claude.com/docs/en/authentication): give each account its own config folder with `CLAUDE_CONFIG_DIR`, for example `alias claude-work='CLAUDE_CONFIG_DIR=~/.claude-work claude'`.

| | Official `CLAUDE_CONFIG_DIR` | cswap |
|---|---|---|
| Run two accounts **at the same time** | ✅ | ❌ (one at a time) |
| Sessions, history, settings, plugins, connector logins | separate for each account | **shared** by all accounts |
| How you switch | a different command or alias | `cswap use <nickname>` |

Pick the official way if you want both accounts open at once. Pick cswap if you want one setup and one history and just change which account it uses.

## Uninstall

```bash
cswap uninstall           # removes ~/.local/bin/cswap, keeps saved accounts
cswap uninstall --purge   # also deletes ~/.local/share/cswap (saved logins)
```

Your current Claude Code login is never touched by uninstalling.

## Development

```bash
python3 tests/test_cswap.py
```

The tests run entirely inside a temporary fake home folder with fake tokens, so they never touch your real login. GitHub Actions runs them automatically on Python 3.8 to 3.14, both as root and as a normal user, on every push and pull request.

Bug reports and ideas are welcome via [issues](https://github.com/mohasara/Claude-Account-Switcher/issues/new/choose). Never paste tokens or login files.

## Terms and disclaimer

cswap is an **unofficial** community tool. It is **not affiliated with, endorsed by, or supported by Anthropic**. "Claude" and "Claude Code" are Anthropic's trademarks.

It is meant for switching between **your own** accounts on **your own** computer. Make sure your use follows [Anthropic's terms](https://www.anthropic.com/legal/consumer-terms) and Claude Code's [legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) page. In particular, never share your login or saved profiles with anyone else.

## License

**GNU GPL v3.** cswap is free and open source, and it stays that way: you may use, study, change and share it, but if you distribute it, or a modified version, you must do so under the same GPL v3 license, with the source code. Nobody can turn it into a closed-source product.

Provided "as is", without warranty. See [LICENSE](LICENSE).
