from types import SimpleNamespace

import relay.llm as llm


def _clear_provider_env(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("RELAY_LLM_PROVIDER", raising=False)
    llm._client = None
    llm._client_provider = None


def test_passthrough_when_no_provider_configured(monkeypatch):
    _clear_provider_env(monkeypatch)

    result = llm.translate_and_adapt(
        "hello there",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )

    assert result == "hello there"


def test_empty_text_short_circuits(monkeypatch):
    _clear_provider_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    result = llm.translate_and_adapt(
        "   ",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )
    assert result == "   "


def test_gemini_preferred_when_both_keys_present(monkeypatch):
    _clear_provider_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")

    assert llm._provider() == "gemini"


def test_explicit_provider_overrides_default(monkeypatch):
    _clear_provider_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")
    monkeypatch.setenv("RELAY_LLM_PROVIDER", "anthropic")

    assert llm._provider() == "anthropic"


def test_gemini_calls_model_and_extracts_text(monkeypatch):
    _clear_provider_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "fake")

    captured = {}

    class FakeModels:
        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text="salut toi")

    class FakeGeminiClient:
        models = FakeModels()

    monkeypatch.setattr(llm, "_get_client", lambda provider: FakeGeminiClient())

    result = llm.translate_and_adapt(
        "hello there",
        source_language="en",
        target_language="fr",
        target_channel="discord",
        target_style="casual",
    )

    assert result == "salut toi"
    assert "hello there" in captured["contents"]
    assert captured["model"] == "gemini-2.5-flash"


def test_anthropic_calls_model_and_extracts_text(monkeypatch):
    _clear_provider_env(monkeypatch)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")

    captured = {}

    class FakeMessages:
        def create(self, **kwargs):
            captured.update(kwargs)
            block = SimpleNamespace(type="text", text="salut toi")
            return SimpleNamespace(content=[block])

    class FakeAnthropicClient:
        messages = FakeMessages()

    monkeypatch.setattr(llm, "_get_client", lambda provider: FakeAnthropicClient())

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
