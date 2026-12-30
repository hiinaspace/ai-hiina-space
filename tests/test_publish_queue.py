import pytest

import publish_queue as pq

GOOD = 'Fine.\n\n```json\n{"verdict": "pass", "findings": [], "edits": []}\n```'


def replies(monkeypatch, *texts):
    queue, asked = list(texts), []

    def ask(slug, *rest):
        asked.append(slug)
        return queue.pop(0), ["claude-test"]

    monkeypatch.setattr(pq, "ask_reviewer", ask)
    return asked


def call():
    return pq.review("slug", "draft", "", "", "policy", "claude-test")


def test_good_reply_is_asked_once(monkeypatch):
    asked = replies(monkeypatch, GOOD, GOOD)
    assert call().verdict == "pass"
    assert len(asked) == 1


@pytest.mark.parametrize(
    "bad", ["no block", '```json\n{"verdict": \n```', '```json\n{"verdict": "maybe"}\n```']
)
def test_unusable_reply_is_retried_then_held_with_the_reply(monkeypatch, bad):
    asked = replies(monkeypatch, bad, GOOD)
    assert call().verdict == "pass"
    assert len(asked) == 2
    replies(monkeypatch, *[bad] * pq.REPLY_ATTEMPTS)
    with pytest.raises(pq.Hold) as e:
        call()
    assert bad in str(e.value)


def test_a_hold_verdict_is_not_retried(monkeypatch):
    asked = replies(monkeypatch, GOOD.replace("pass", "hold"), GOOD)
    assert call().verdict == "hold"
    assert len(asked) == 1


def test_lint_failure_shows_errors_not_warnings(monkeypatch):
    from types import SimpleNamespace

    err = "ERROR dist/index.md: [size] 35015 bytes\n" + "WARN  x: [second-person] y\n" * 300
    monkeypatch.setattr(
        pq, "run", lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr=err)
    )
    monkeypatch.setattr(pq, "ROOT", pq.ROOT / "nowhere")
    assert pq.lint() == "ERROR dist/index.md: [size] 35015 bytes"
