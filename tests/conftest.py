"""Importing relay.agent runs load_dotenv() at module scope, which pulls in
whatever real .env the developer has locally (real API keys included). Tests
must not depend on that — this fixture keeps every test's LLM provider
selection deterministic regardless of what's actually configured on disk.
"""

import pytest

import relay.llm as llm


@pytest.fixture(autouse=True)
def _isolated_llm_env(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("RELAY_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("RELAY_MODEL", raising=False)
    llm._client = None
    llm._client_provider = None
