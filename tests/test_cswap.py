#!/usr/bin/env python3
"""Self-contained tests for cswap. Runs entirely in a temporary fake HOME; never touches real files.

    python3 tests/test_cswap.py
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CSWAP = os.path.join(os.path.dirname(HERE), "cswap")
FAIL = []
ALL_OUTPUT = []
SECRETS = []


def check(cond, label):
    print(("  ok   " if cond else "  FAIL ") + label)
    if not cond:
        FAIL.append(label)


def fake_login(n, days=30):
    exp = int((time.time() + days * 86400) * 1000)
    tok = {"accessToken": "FAKE-ACCESS-%s" % n,
           "refreshToken": "FAKE-REFRESH-%s" % n,
           "expiresAt": exp, "refreshTokenExpiresAt": exp, "scopes": ["user:inference"],
           "subscriptionType": "max", "accountUuid": "acc-%s" % n, "organizationUuid": "org-%s" % n}
    acc = {"accountUuid": "acc-%s" % n, "organizationUuid": "org-%s" % n,
           "emailAddress": "%s@example.com" % n, "displayName": n}
    SECRETS.extend([tok["accessToken"], tok["refreshToken"]])
    return tok, acc


class Env:
    def __init__(self):
        self.home = tempfile.mkdtemp(prefix="cswap-test-")
        self.proc = os.path.join(self.home, "fakeproc")
        os.makedirs(self.proc)
        os.makedirs(os.path.join(self.home, ".claude"))
        self.creds = os.path.join(self.home, ".claude", ".credentials.json")
        self.cfg = os.path.join(self.home, ".claude.json")
        self.store = os.path.join(self.home, ".local", "share", "cswap")

    def login(self, n, days=30):
        tok, acc = fake_login(n, days)
        creds = self.read(self.creds) if os.path.exists(self.creds) else {
            "mcpOAuth": {"plugin:x|1": {"accessToken": "FAKE-MCP-TOKEN"}}}
        cfg = self.read(self.cfg) if os.path.exists(self.cfg) else {
            "projects": {"/p": {"history": [1, 2, 3]}}, "numStartups": 7, "userID": "u1",
            "lastPrompt": "broken emoji \ud83d here"}
        creds["claudeAiOauth"] = tok
        cfg["oauthAccount"] = acc
        self.write(self.creds, creds)
        self.write(self.cfg, cfg)
        return tok, acc

    @staticmethod
    def read(p):
        with open(p) as f:
            return json.load(f)

    @staticmethod
    def write(p, d):
        with open(p, "w") as f:
            json.dump(d, f)
        os.chmod(p, 0o600)

    def run(self, *args, stdin=None, extra_env=None):
        env = {"HOME": self.home, "PATH": "/usr/bin:/bin", "CSWAP_PROC_ROOT": self.proc,
               "NO_COLOR": "1"}
        env.update(extra_env or {})
        r = subprocess.run([sys.executable, CSWAP] + list(args), env=env, input=stdin,
                           capture_output=True, text=True)
        ALL_OUTPUT.append(r.stdout + r.stderr)
        return r

    def run_tty(self, args, typed, extra_env=None):
        """Run cswap with a real terminal on stdin (for interactive questions)."""
        import pty
        env = {"HOME": self.home, "PATH": "/usr/bin:/bin", "CSWAP_PROC_ROOT": self.proc, "NO_COLOR": "1"}
        env.update(extra_env or {})
        master, slave = pty.openpty()
        proc = subprocess.Popen([sys.executable, CSWAP] + list(args), env=env, stdin=slave,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        os.close(slave)
        os.write(master, typed.encode())
        out, err = proc.communicate(timeout=30)
        os.close(master)
        ALL_OUTPUT.append(out + err)
        return proc.returncode, out, err

    def fake_claude(self, running):
        d = os.path.join(self.proc, "4242")
        if running:
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "comm"), "w") as f:
                f.write("claude\n")
        else:
            shutil.rmtree(d, ignore_errors=True)


def main():
    e = Env()
    try:
        print("save / list")
        r = e.run("list")
        check(r.returncode == 0 and "No saved accounts" in r.stdout, "list works with no accounts")
        tokA, accA = e.login("alice")
        r = e.run("save", "work")
        check(r.returncode == 0, "save work")
        st = os.stat(e.store)
        check(stat.S_IMODE(st.st_mode) == 0o700, "store dir is 700")
        pf = os.path.join(e.store, "profiles", "work.json")
        check(stat.S_IMODE(os.stat(pf).st_mode) == 0o600, "profile file is 600")
        check(e.read(pf)["claudeAiOauth"] == tokA, "profile holds alice token")
        check(set(e.read(pf)) == {"cswap", "name", "savedAt", "claudeAiOauth", "oauthAccount"},
              "profile holds only the two login keys (no mcpOAuth)")

        print("refusals")
        check(e.run("save", "../evil").returncode != 0, "bad nickname refused")
        check(e.run("save", "other").returncode != 0, "same account under 2nd name refused")
        check(e.run("use", "nope").returncode != 0, "unknown nickname refused")

        tokB, accB = e.login("bob")  # simulates /login with second account
        r = e.run("save", "work")
        check(r.returncode != 0 and "different account" in r.stderr, "nickname clash refused")
        check(e.run("save", "home").returncode == 0, "save home")
        tokC, accC = e.login("carol")
        r = e.run("use", "work")
        check(r.returncode != 0 and "not saved" in r.stderr, "switch away from unsaved login refused")
        check(e.run("save", "lab").returncode == 0, "save lab (third account)")

        print("switching")
        before_creds, before_cfg = e.read(e.creds), e.read(e.cfg)
        e.fake_claude(True)
        r = e.run("use", "work")
        check(r.returncode != 0 and "running" in r.stderr, "refuses while Claude is running")
        check(e.read(e.creds) == before_creds, "nothing changed after refusal")
        e.fake_claude(False)
        r = e.run("use", "work")
        check(r.returncode == 0, "use work")
        c, g = e.read(e.creds), e.read(e.cfg)
        check(c["claudeAiOauth"] == tokA and g["oauthAccount"] == accA, "alice is live")
        check({k: v for k, v in c.items() if k != "claudeAiOauth"} ==
              {k: v for k, v in before_creds.items() if k != "claudeAiOauth"}, "mcpOAuth untouched")
        check({k: v for k, v in g.items() if k != "oauthAccount"} ==
              {k: v for k, v in before_cfg.items() if k != "oauthAccount"}, "other config untouched")
        check(stat.S_IMODE(os.stat(e.creds).st_mode) == 0o600, "credentials still 600")
        check(stat.S_IMODE(os.stat(e.cfg).st_mode) == 0o600, ".claude.json still 600")
        check(not [f for f in os.listdir(os.path.join(e.home, ".claude")) if f.startswith(".cswap-")],
              "no temp files left behind")

        print("token refresh sync")
        c = e.read(e.creds)
        c["claudeAiOauth"]["accessToken"] = "FAKE-ROTATED-ACCESS-alice"
        c["claudeAiOauth"]["refreshToken"] = "FAKE-ROTATED-REFRESH-alice"
        SECRETS.extend(["FAKE-ROTATED-ACCESS-alice", "FAKE-ROTATED-REFRESH-alice"])
        e.write(e.creds, c)
        check(e.run("use", "home").returncode == 0, "use home")
        check(e.read(pf)["claudeAiOauth"]["refreshToken"] == "FAKE-ROTATED-REFRESH-alice",
              "work profile got the rotated token")
        check(e.read(e.creds)["claudeAiOauth"] == tokB, "bob is live")

        print("undo / same account / list")
        r = e.run("undo")
        check(r.returncode == 0 and e.read(e.cfg)["oauthAccount"] == accA, "undo goes back to alice")
        r = e.run("undo")
        check(r.returncode == 0 and e.read(e.cfg)["oauthAccount"] == accB, "undo again toggles to bob")
        r = e.run("use", "home")
        check(r.returncode == 0 and "already" in r.stdout, "use active account is a no-op")
        r = e.run("list")
        check(r.returncode == 0 and "home" in r.stdout and "lab" in r.stdout, "list shows accounts")
        check(e.run("status").returncode == 0, "status works")
        check(e.run().returncode == 0, "no-arg shows status")

        print("expiry")
        e.login("dave", days=-1)
        e.run("save", "old")
        e.login("bob")
        r = e.run("list")
        check("'old' has ended" in r.stderr and "automatically" in r.stderr, "list shows renew hint for ended login")
        r = e.run("use", "old")
        check(r.returncode == 0 and "has ended" in r.stderr and "/login" in r.stderr,
              "switching to an ended login works and explains how to renew")
        e.login("bob")

        print("automatic save after renewal")
        r = e.run("use", "old")  # switch to the ended login ('dave')...
        tokD, accD = e.login("dave", days=30)  # ...then a fresh /login with the same account
        r = e.run("list")
        old_pf = os.path.join(e.store, "profiles", "old.json")
        check(e.read(old_pf)["claudeAiOauth"] == tokD, "list stored the renewed login automatically")
        check("stored the new login of 'old'" in r.stdout, "list tells you the renewed login was stored")
        check("has ended" not in r.stderr, "no renew warning after renewal")
        r = e.run("list")
        check("stored the new login" not in r.stdout, "no message when nothing changed")
        c = e.read(e.creds)
        c["claudeAiOauth"]["accessToken"] = "FAKE-REFRESHED-ACCESS-dave"  # routine token refresh
        c["claudeAiOauth"]["refreshTokenExpiresAt"] -= 1300  # real refreshes nudge the end date ~1s
        SECRETS.append("FAKE-REFRESHED-ACCESS-dave")
        e.write(e.creds, c)
        r = e.run("status")
        check(e.read(old_pf)["claudeAiOauth"]["accessToken"] == "FAKE-REFRESHED-ACCESS-dave",
              "status stores routine token refreshes too")
        check("stored the new login" not in r.stdout, "routine refresh is saved silently")
        r = e.run("sync")
        check(r.returncode == 0 and "up to date" in r.stdout, "sync command works")
        n_profiles = len(os.listdir(os.path.join(e.store, "profiles")))
        e.login("erin")  # a brand-new account is never saved silently
        r = e.run("sync")
        check(r.returncode != 0 and "not saved" in r.stderr, "sync refuses an unsaved account")
        e.run("list")
        check(len(os.listdir(os.path.join(e.store, "profiles"))) == n_profiles, "list never creates profiles")
        e.login("bob")

        print("file safety")
        os.chmod(pf, 0o644)
        e.run("list")
        check(stat.S_IMODE(os.stat(pf).st_mode) == 0o600, "loose profile permissions tightened")
        lab = os.path.join(e.store, "profiles", "lab.json")
        os.rename(lab, lab + ".bak")
        os.symlink(lab + ".bak", lab)
        check(e.run("use", "lab").returncode != 0, "symlinked profile refused")
        os.unlink(lab)
        os.rename(lab + ".bak", lab)
        os.rename(e.creds, e.creds + ".real")
        os.symlink(e.creds + ".real", e.creds)
        check(e.run("use", "lab").returncode != 0, "symlinked live credentials refused")
        os.unlink(e.creds)
        os.rename(e.creds + ".real", e.creds)
        with open(e.cfg, "w") as f:
            f.write("{broken")
        r = e.run("use", "lab")
        check(r.returncode != 0 and "not valid JSON" in r.stderr, "broken JSON reported cleanly")
        e.write(e.cfg, {"oauthAccount": accB, "numStartups": 1})  # repair the config

        print("mismatched login files")
        e.login("bob")
        g = e.read(e.cfg)
        g["oauthAccount"] = accA  # token is bob's, account info says alice
        e.write(e.cfg, g)
        before_work = e.read(pf)
        r = e.run("use", "home")
        check(r.returncode != 0 and "disagree" in r.stderr, "use refuses when files disagree")
        check(e.run("save", "x").returncode != 0, "save refuses when files disagree")
        e.run("list")
        e.run("status")
        check(e.read(pf) == before_work, "no profile was overwritten by a mixed-up login")
        e.login("bob")

        print("plan names")
        cases = [({"planDisplayName": "Ultra"}, {}, "Ultra"),
                 ({}, {"subscriptionType": "max", "rateLimitTier": "default_claude_max_20x"}, "Ultra"),
                 ({}, {"subscriptionType": "max", "rateLimitTier": "default_claude_max_5x"}, "Max"),
                 ({}, {"subscriptionType": "pro"}, "Pro"),
                 ({"planDisplayName": "SomeFuturePlan"}, {"subscriptionType": "max"}, "SomeFuturePlan")]
        for i, (acc_extra, tok_extra, want) in enumerate(cases):
            n = "plan%d" % i
            tok, acc = fake_login(n)
            tok.update(tok_extra); acc.update(acc_extra)
            prof = {"cswap": 1, "name": n, "savedAt": "x", "claudeAiOauth": tok, "oauthAccount": acc}
            path = os.path.join(e.store, "profiles", n + ".json")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o600)
            with os.fdopen(fd, "w") as f:
                json.dump(prof, f)
        out = e.run("list").stdout
        for i, (_, _, want) in enumerate(cases):
            line = [l for l in out.splitlines() if " plan%d " % i in l]
            check(bool(line) and (" %s" % want[:10]) in line[0], "plan%d shows %s" % (i, want))
        for i in range(len(cases)):
            e.run("remove", "plan%d" % i, "-y")
        r = e.run("status")
        check("[Max]" in r.stdout, "status shows plan")

        print("rename / aliases")
        before = e.read(os.path.join(e.store, "profiles", "lab.json"))
        r = e.run("rename", "lab", "science")
        check(r.returncode == 0 and not os.path.exists(os.path.join(e.store, "profiles", "lab.json")),
              "rename removes the old name")
        newp = e.read(os.path.join(e.store, "profiles", "science.json"))
        check(newp["claudeAiOauth"] == before["claudeAiOauth"] and newp["name"] == "science", "rename keeps the login")
        check(stat.S_IMODE(os.stat(os.path.join(e.store, "profiles", "science.json")).st_mode) == 0o600,
              "renamed profile is 600")
        check(e.run("mv", "science", "work").returncode != 0, "rename onto an existing name refused")
        check(e.run("rename", "nope", "x").returncode != 0, "rename of unknown name refused")
        check(e.run("rename", "science", "../x").returncode != 0, "rename to a bad name refused")
        check(e.run("mv", "science", "lab").returncode == 0, "mv alias works")
        check(e.run("current").returncode == 0, "current alias works")
        r = e.run("save", "dup")  # live = bob, saved as 'home'
        check(r.returncode != 0 and "cswap rename home dup" in r.stderr, "duplicate-save hint suggests rename")

        print("remove")
        check(e.run("remove", "lab").returncode != 0, "remove without -y on non-tty refused")
        check(e.run("delete", "lab", "-y").returncode == 0, "remove -y (via delete alias)")
        check(not os.path.exists(lab), "profile deleted")

        print("override warnings")
        for var in ("ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_OAUTH_TOKEN"):
            env = {"HOME": e.home, "PATH": "/usr/bin:/bin", "CSWAP_PROC_ROOT": e.proc, "NO_COLOR": "1", var: "1"}
            r = subprocess.run([sys.executable, CSWAP, "status"], env=env, capture_output=True, text=True)
            check(var in r.stderr and "no effect" in r.stderr, "warns about %s" % var)
        with open(os.path.join(e.home, ".claude", "settings.json"), "w") as f:
            json.dump({"apiKeyHelper": "/bin/echo"}, f)
        r = e.run("status")
        check("apiKeyHelper" in r.stderr, "warns about apiKeyHelper in settings.json")
        os.unlink(os.path.join(e.home, ".claude", "settings.json"))

        print("use without nickname (toggle)")
        f = Env()
        try:
            r = f.run("use")
            check(r.returncode != 0 and "two saved accounts" in r.stderr, "toggle needs two accounts")
            tA, aA = f.login("ann")
            f.run("save", "one")
            r = f.run("use")
            check(r.returncode != 0 and "you have 1" in r.stderr, "toggle with one account refused")
            tB, aB = f.login("ben")
            f.run("save", "two")
            r = f.run("use")
            check(r.returncode == 0 and f.read(f.cfg)["oauthAccount"] == aA, "cswap use toggles two -> one")
            r = f.run("switch")
            check(r.returncode == 0 and f.read(f.cfg)["oauthAccount"] == aB, "cswap switch toggles back one -> two")
            f.login("cat")  # an unsaved third login is live
            r = f.run("use")
            check(r.returncode != 0 and "can't tell" in r.stderr and f.read(f.cfg)["oauthAccount"]["emailAddress"] == "cat@example.com",
                  "toggle refuses when the live account is not one of the two")
            f.run("save", "three")
            r = f.run("use")
            check(r.returncode != 0 and "you have 3" in r.stderr and "one, three, two" in r.stderr,
                  "toggle with three accounts asks which one")
            check(f.run("use", "one").returncode == 0, "named use still works with three accounts")

            code, out, err = f.run_tty(["use"], "3\n")  # menu: one, three, two -> 3 = two
            check(code == 0 and "Switch to which account?" in out and f.read(f.cfg)["oauthAccount"] == aB,
                  "menu with three accounts, pick by number")
            code, out, err = f.run_tty(["use"], "three\n")
            check(code == 0 and f.read(f.cfg)["oauthAccount"]["emailAddress"] == "cat@example.com",
                  "menu, pick by name")
            code, out, err = f.run_tty(["use"], "\n")
            check(code != 0 and "cancelled" in err and f.read(f.cfg)["oauthAccount"]["emailAddress"] == "cat@example.com",
                  "menu, Enter cancels without switching")
            code, out, err = f.run_tty(["use"], "9\n")
            check(code != 0 and "not one of the choices" in err, "menu, invalid choice refused")

            r = f.run("use", "-")
            check(r.returncode == 0 and f.read(f.cfg)["oauthAccount"] == aB, "use - goes back to the previous account")
            r = f.run("use", "-")
            check(r.returncode == 0 and f.read(f.cfg)["oauthAccount"]["emailAddress"] == "cat@example.com",
                  "use - again toggles back")
        finally:
            shutil.rmtree(f.home, ignore_errors=True)

        print("linux conventions")
        r = e.run("list", "--names")
        names = r.stdout.split()
        check(r.returncode == 0 and "home" in names and "work" in names and "NAME" not in r.stdout,
              "list --names prints plain nicknames")
        check(r.stderr == "", "list --names prints nothing else")
        check(e.run("whoami").returncode == 0, "whoami alias works")
        for sh in ("bash", "zsh"):
            r = e.run("completion", sh)
            check(r.returncode == 0 and "complete -F _cswap cswap" in r.stdout, "completion %s prints a script" % sh)
        if shutil.which("bash"):
            script = os.path.join(e.home, "comp.sh")
            with open(script, "w") as f:
                f.write(e.run("completion", "bash").stdout)
            bindir = os.path.join(e.home, "shim")
            os.makedirs(bindir, exist_ok=True)
            with open(os.path.join(bindir, "cswap"), "w") as f:
                f.write("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, CSWAP))
            os.chmod(os.path.join(bindir, "cswap"), 0o755)
            probe = ('source %s; COMP_WORDS=(cswap use ""); COMP_CWORD=2; _cswap; echo "${COMPREPLY[@]}"; '
                     'COMP_WORDS=(cswap sw); COMP_CWORD=1; _cswap; echo "${COMPREPLY[@]}"' % script)
            r = subprocess.run(["bash", "-c", probe], capture_output=True, text=True,
                               env={"HOME": e.home, "PATH": bindir + ":/usr/bin:/bin", "CSWAP_PROC_ROOT": e.proc})
            lines = r.stdout.splitlines()
            check(len(lines) == 2 and "home" in lines[0].split() and "-" in lines[0].split(),
                  "bash completion offers nicknames and '-' after 'use'")
            check(len(lines) == 2 and lines[1].split() == ["switch"], "bash completion completes commands")

        print("help / install")
        check(e.run("help").returncode == 0 and "quick start" in ALL_OUTPUT[-1], "help")
        check(e.run("use", "-h").returncode == 0, "use -h")
        check(e.run("help", "save").returncode == 0, "help save")
        r = e.run("install")
        dest = os.path.join(e.home, ".local", "bin", "cswap")
        check(r.returncode == 0 and os.access(dest, os.X_OK) and not os.path.islink(dest), "install copies")
        check(e.run("install").returncode == 0, "install again (update) works")
        r = e.run("uninstall")
        check(r.returncode == 0 and not os.path.exists(dest), "uninstall")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w") as f:
            f.write("#!/bin/sh\necho other tool\n")
        check(e.run("install").returncode != 0, "install refuses to overwrite a foreign file")
        check(e.run("uninstall").returncode != 0, "uninstall refuses to remove a foreign file")

        print("tab completion setup (install asks first)")
        g = Env()
        try:
            ZSH = {"SHELL": "/bin/zsh"}
            zshrc = os.path.join(g.home, ".zshrc")
            original = "export FOO=1\nalias ll='ls -l'\n"
            with open(zshrc, "w") as f:
                f.write(original)
            os.chmod(zshrc, 0o600)
            read = lambda: open(zshrc).read()

            code, out, err = g.run_tty(["install"], "n\n", ZSH)
            check(code == 0 and "Enable tab completion" in out and read() == original, "answer no: .zshrc untouched")
            r = g.run("install", extra_env=ZSH)
            check(r.returncode == 0 and "Enable tab completion" not in r.stdout and read() == original,
                  "no terminal: never asks, never edits")
            g.run("install", "--no-completion", extra_env=ZSH)
            check(read() == original, "--no-completion: untouched")

            code, out, err = g.run_tty(["install"], "y\n", ZSH)
            text = read()
            check(code == 0 and text.startswith(original) and text.count("# >>> cswap completion >>>") == 1,
                  "answer yes: marked block appended, original kept")
            check('command -v cswap >/dev/null 2>&1 && eval "$(cswap completion zsh)"' in text,
                  "block is guarded against a missing cswap")
            check(stat.S_IMODE(os.stat(zshrc).st_mode) == 0o600, ".zshrc permissions preserved")
            code, out, err = g.run_tty(["install"], "y\n", ZSH)
            check("Enable tab completion" not in out and read().count("# >>> cswap completion >>>") == 1,
                  "install again: no question, no duplicate")
            r = g.run("uninstall", extra_env=ZSH)
            check(r.returncode == 0 and read() == original, "uninstall restores .zshrc exactly")

            r = g.run("install", "--completion", extra_env=ZSH)
            check(read().count("# >>> cswap completion >>>") == 1, "--completion enables without asking")
            g.run("uninstall", extra_env=ZSH)
            check(read() == original, "and uninstall removes it again")

            # guard: if cswap is gone, the block prints nothing and does no harm
            r = subprocess.run([shutil.which("bash") or "/bin/bash", "-c",
                                'command -v cswap >/dev/null 2>&1 && eval "$(cswap completion bash)"; echo done'],
                               capture_output=True, text=True, env={"PATH": "/nonexistent", "HOME": g.home})
            check(r.stdout.strip() == "done" and r.stderr == "", "guard line is silent when cswap is missing")

            # never edit a symlinked rc file (dotfile managers)
            real = os.path.join(g.home, "dotfiles-zshrc")
            os.rename(zshrc, real)
            os.symlink(real, zshrc)
            r = g.run("install", "--completion", extra_env=ZSH)
            check(open(real).read() == original and "symbolic link" in r.stderr, "symlinked .zshrc never edited")
            os.unlink(zshrc)
            os.rename(real, zshrc)
            if os.getuid() != 0:  # root can write read-only files, so this check only means something for users
                os.chmod(zshrc, 0o400)
                r = g.run("install", "--completion", extra_env=ZSH)
                check(read() == original and "read-only" in r.stderr, "read-only .zshrc never edited")
                os.chmod(zshrc, 0o600)

            # bash: completion file if bash-completion is installed, otherwise a guarded .bashrc block
            BASH = {"SHELL": "/bin/bash"}
            bashrc = os.path.join(g.home, ".bashrc")
            with open(bashrc, "w") as f:
                f.write("# my bashrc\n")
            cfile = os.path.join(g.home, ".local", "share", "bash-completion", "completions", "cswap")
            r = g.run("install", "--completion", extra_env=BASH)
            used_file = os.path.isfile(cfile)
            check(used_file or open(bashrc).read().count("# >>> cswap completion >>>") == 1,
                  "bash completion enabled (%s)" % ("completion file" if used_file else ".bashrc block"))
            if used_file:
                check(open(bashrc).read() == "# my bashrc\n", "bash with bash-completion: .bashrc untouched")
            g.run("uninstall", extra_env=BASH)
            check(not os.path.exists(cfile) and open(bashrc).read() == "# my bashrc\n", "uninstall removes bash completion")

            r = g.run("install", extra_env={"SHELL": "/usr/bin/fish"})
            check(r.returncode == 0 and "bash and zsh" in r.stdout, "other shells: just a note")
        finally:
            shutil.rmtree(g.home, ignore_errors=True)

        print("secrecy")
        blob = "\n".join(ALL_OUTPUT)
        check(not any(s in blob for s in SECRETS + ["FAKE-MCP-TOKEN"]), "no token ever printed")
    finally:
        shutil.rmtree(e.home, ignore_errors=True)
    print("\n%s (%d failed)" % ("PASSED" if not FAIL else "FAILED", len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
