import re

import publish_lint as pl

DENY = [("natto", re.compile(r"(?<!\w)natto(?!\w)", re.IGNORECASE))]


def rules(text: str) -> list[str]:
    return [f.rule for f in pl.lint_text("x", text, DENY) if f.level == "error"]


def test_denylist_word_boundary():
    assert rules("ran on Natto last night") == ["denylist"]
    assert rules("nattokinase supplement") == []


def test_email_allowlist():
    assert rules("mail hiina@hiina.space") == []
    assert rules("mail someone@example.org") == ["email"]
    assert rules("see https://medium.com/@author/post") == []


def test_paths_ips_and_private_links():
    assert rules("in ~/code/foo") == ["home path"]
    assert rules("host 192.168.1.20 and 10.0.0.5") == ["private IPv4"]
    assert rules("public 8.8.8.8") == []
    assert rules("https://claude.ai/artifact/abc") == ["private claude.ai link"]


def test_second_person_is_warning_only():
    found = pl.lint_text("x", "runs on your homelab", DENY)
    assert [f.level for f in found] == ["warn"]


def test_git_identity_allows_github_web_merges(monkeypatch, tmp_path):
    import subprocess

    hiina = "Hiina <hiina@hiina.space>"
    web = "Hiina <60050507+hiinaspace@users.noreply.github.com>\tGitHub <noreply@github.com>"
    log = {
        "ok": f"a1\t{hiina}\t{hiina}\nb2\t{web}",
        "bad": "c3\tSomeone <someone@example.com>\tGitHub <noreply@github.com>",
    }
    state = {"log": "ok"}

    def fake_run(cmd, **kw):
        if cmd[3:5] == ["config", "user.name"]:
            out = "Hiina"
        elif cmd[3:5] == ["config", "user.email"]:
            out = "hiina@hiina.space"
        else:
            out = log[state["log"]]
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    monkeypatch.setattr(pl.subprocess, "run", fake_run)
    assert pl.lint_git_identity(tmp_path) == []
    state["log"] = "bad"
    found = pl.lint_git_identity(tmp_path)
    assert len(found) == 1 and "someone@example.com" in str(found[0])
