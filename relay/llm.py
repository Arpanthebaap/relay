"""Translates + tone-adapts a message as it crosses from one channel/person
to the other side of a bridge. Isolated in one function so the model/provider
is trivial to swap.
"""

from __future__ import annotations

import os

from relay.styles import guide_for

_MODEL = os.environ.get("RELAY_MODEL", "claude-haiku-4-5-20251001")

_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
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

    if not os.environ.get("ANTHROPIC_API_KEY"):
        # Resilience fallback: keep the relay wiring functional even without
        # an LLM key configured (useful when smoke-testing channel plumbing).
        return text

    channel_guide = guide_for(target_channel)
    instructions = [
        f"Target channel: {target_channel} — {channel_guide}",
        f"Target style/persona: {target_style}",
    ]
    if translate and source_language != target_language:
        instructions.append(
            f"Translate from {source_language} to {target_language}."
        )
    else:
        instructions.append("Keep the same language; only adapt tone/formatting.")

    client = _get_client()
    response = client.messages.create(
        model=_MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": "\n".join(instructions) + f"\n\nMessage:\n{text}",
            }
        ],
    )
    return "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    ).strip() or text
