"""Answering: a provider that does a thinking step's job in the agent's place.

A thinking tool's `answered_by` is "agent" (the default) or a provider that offers
`answering.answer`; the kit ships `gemini`. Nothing here reaches Gemini: its program's
one request is replaced by the test.
"""

import json

from test_runner import BEGIN, BEGIN_CODE

POSTS = '''task = "write-the-posts"
kind = "agent"
service = true
title = "Fake posts"
about = "Writes the posts."
'''
FLOW = '''title = "Test"

[steps.begin]
tool = "custom-fake-begin"

[steps.posts]
tool = "custom-fake-posts"
after = ["begin"]
'''
SERMON = "2026-03-08-the-good-shepherd"


def set_up(church):
    church.own_tool("fake-posts", POSTS, prompt="Write what $church posts with this sermon.")
    church.own_tool("fake-begin", BEGIN, BEGIN_CODE)
    flow = church.flow("test", FLOW)
    church.kit("start", "test", "--name", "a.mp3", "--title", "The Good Shepherd")
    return flow


def gemini(church):
    return church.providers.module(church.providers.get("gemini"))


def test_the_agent_answers_unless_a_provider_is_named(church, capsys):
    set_up(church)
    tool = church.tools.get("custom-fake-posts")
    assert tool.settings["answered_by"]["default"] == "agent"
    assert tool.settings["answered_by"]["choices"] == ["agent", "gemini"]  # each provider that offers answering
    code, said = church.kit("do", SERMON, "posts", capsys=capsys)
    assert "this one is the agent's" in said


def test_gemini_answers_in_the_agents_place(church, capsys, monkeypatch):
    flow = set_up(church)
    church.write("config/custom-fake-posts.toml", 'answered_by = "gemini"\n')
    church.tools.config.cache_clear()

    # Without a key, the step is not ready, and says what is needed.
    code, said = church.kit("do", SERMON, "posts", capsys=capsys)
    assert "not set up" in said and "A Gemini key is available to this machine" in said

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    church.tools._lacking.cache_clear()
    sent = {}

    def ask(settings, path, body=None, timeout=180):
        sent.update(path=path, body=body)
        reply = json.dumps({"wording": {"youtube": {"title": "T", "words": "W"}}})
        return {"candidates": [{"content": {"parts": [{"text": reply}]}}]}

    monkeypatch.setattr(gemini(church), "ask", ask)
    code, said = church.kit("do", SERMON, "posts", capsys=capsys)
    assert code == 0 and "wording: saved" in said
    assert sent["path"] == "/gemini-4-hydrogen:generateContent"  # the provider's own model setting
    assert "Write what Grace Chapel posts" in sent["body"]["systemInstruction"]["parts"][0]["text"]
    record = church.records.read(SERMON)
    assert record["places"]["youtube"] == {"title": "T", "words": "W"}
    assert church.flows.state(flow, record)["posts"]["state"] == "done"

    # A tool's own `model` is asked instead of the provider's.
    church.write("config/custom-fake-posts.toml", 'answered_by = "gemini"\nmodel = "gemini-test"\n')
    church.tools.config.cache_clear()
    church.kit("do", SERMON, "posts", "--again", capsys=capsys)
    assert sent["path"] == "/gemini-test:generateContent"

    # The church's work uses Gemini, so `kit providers` says so, and why.
    code, said = church.kit("providers", capsys=capsys)
    assert "answering" in said and "`answered_by` in config/custom-fake-posts.toml" in said
    assert [line for line in said.splitlines() if line.startswith("gemini")][0].split()[1:3] == ["set", "up"]


def test_when_gemini_fails_the_job_is_the_agents(church, capsys, monkeypatch):
    flow = set_up(church)
    church.write("config/custom-fake-posts.toml", 'answered_by = "gemini"\n')
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def ask(settings, path, body=None, timeout=180):
        raise SystemExit("Gemini answered 403. The key was refused.")

    monkeypatch.setattr(gemini(church), "ask", ask)
    code, said = church.kit("do", SERMON, "posts", capsys=capsys)
    assert "Google Gemini failed: Gemini answered 403" in said and "now the agent's" in said
    folder = church.home / "work" / SERMON / "posts"
    job = (folder / "job.md").read_text(encoding="utf-8")
    assert "Google Gemini could not answer this" in job and "Answer it yourself" in job and "uv run kit tell" in job

    # The agent's answer is taken, and Gemini is not asked over it.
    (folder / "answer.json").write_text(json.dumps({"wording": {"youtube": {"title": "T", "words": "W"}}}), encoding="utf-8")
    code, said = church.kit("do", SERMON, "posts", capsys=capsys)
    assert code == 0 and "wording: saved" in said
    assert church.flows.state(flow, church.records.read(SERMON))["posts"]["state"] == "done"


def test_answered_by_must_name_a_provider_that_answers(church):
    set_up(church)
    church.write("config/custom-fake-posts.toml", 'answered_by = "github"\n')
    errors = "\n".join(church.check.check().errors)
    assert "'answered_by' is 'github'; it must be one of: agent, gemini" in errors


def test_the_key_can_be_named_in_an_agents_own_store(church, capsys, monkeypatch):
    church.write("config/gemini.toml", 'credential = "custom.gemini"\n')
    provider = church.providers.get("gemini")
    assert church.providers.lacking(provider) == []  # the store holds the key, so nothing is missing here
    church.write("config/gemini.toml", "")
    church.providers.config.cache_clear()
    assert "A Gemini key is available to this machine" in church.providers.lacking(provider)[0]

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini(church), "ask", lambda settings, path, body=None, timeout=60: {"displayName": "Gemini Test"})
    code, said = church.kit("provider", "gemini", "--check", capsys=capsys)
    assert code == 0 and "the key works" in said and "Gemini Test" in said
