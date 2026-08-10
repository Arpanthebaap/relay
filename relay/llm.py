"""Translates + tone-adapts a message as it crosses from one channel/person
to the other side of a bridge. Isolated behind translate_and_adapt() so the
model/provider is trivial to swap — supports Gemini (free tier) and Claude.
"""

from __future__ import annotations

import os

from relay.styles import guide_for

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "anthropic": "claude-haiku-4-5-20251001",
}

_client = None
_client_provider = None


def _provider() -> str | None:
    """Which LLM provider to use, if any. Explicit RELAY_LLM_PROVIDER wins;
    otherwise prefer Gemini (free tier) when its key is present, then Claude.
    """
    explicit = os.environ.get("RELAY_LLM_PROVIDER")
    if explicit:
        return explicit
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return None


def _model(provider: str) -> str:
    return os.environ.get("RELAY_MODEL") or DEFAULT_MODELS[provider]


def _get_client(provider: str):
    global _client, _client_provider
    if _client is None or _client_provider != provider:
        if provider == "gemini":
            from google import genai

            _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        elif provider == "anthropic":
            import anthropic

            _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
        else:
            raise ValueError(f"Unknown RELAY_LLM_PROVIDER: {provider!r}")
        _client_provider = provider
    return _client


SYSTEM_PROMPT = """You relay a message from one person to another across two \
different chat apps. Rewrite the message so it reads naturally to the \
recipient: translate it into their language if needed, and match the tone \
and formatting conventions of the channel they'll read it on.

Rules:
- Preserve the actual meaning and any facts, numbers, names, links exactly.
- Do not add commentary, labels, or explain that you translated/adapted it.
- Do not add a greeting or sign-off unless the original message has one.
- Output ONLY the rewritten message text, nothing else.
"""


def translate_and_adapt(
    text: str,
    *,
    source_language: str,
    target_language: str,
    target_channel: str,
    target_style: str,
    translate: bool = True,
) -> str:
    if not text or not text.strip():
        return text

    provider = _provider()
    if provider is None:
        # Resilience fallback: keep the relay wiring functional even without
        # an LLM key configured (useful when smoke-testing channel plumbing).
        return text

    channel_guide = guide_for(target_channel)
    instructions = [
        f"Target channel: {target_channel} — {channel_guide}",
        f"Target style/persona: {target_style}",
    ]
    if translate and source_language != target_language:
        instructions.append(f"Translate from {source_language} to {target_language}.")
    else:
        instructions.append("Keep the same language; only adapt tone/formatting.")

    user_content = "\n".join(instructions) + f"\n\nMessage:\n{text}"
    client = _get_client(provider)

    if provider == "gemini":
        response = client.models.generate_content(
            model=_model(provider),
            contents=f"{SYSTEM_PROMPT}\n\n{user_content}",
        )
        return (response.text or "").strip() or text

    response = client.messages.create(
        model=_model(provider),
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )
    return "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    ).strip() or text
