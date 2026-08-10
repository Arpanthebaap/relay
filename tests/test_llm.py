from types import SimpleNamespace

import relay.llm as llm


def test_passthrough_when_no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    result = llm.translate_and_adapt(
        "hello there",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )

    assert result == "hello there"


def test_empty_text_short_circuits(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-fake")
    result = llm.translate_and_adapt(
        "   ",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )
    assert result == "   "


def test_calls_model_and_extracts_text(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-fake")

    captured = {}

    class FakeMessages:
        def create(self, **kwargs):
            captured.update(kwargs)
            block = SimpleNamespace(type="text", text="salut toi")
            return SimpleNamespace(content=[block])

    class FakeClient:
        messages = FakeMessages()

    monkeypatch.setattr(llm, "_get_client", lambda: FakeClient())

    result = llm.translate_and_adapt(
        "hello there",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )

    assert result == "salut toi"
    assert "hello there" in captured["messages"][0]["content"]
    assert captured["system"] == llm.SYSTEM_PROMPT
