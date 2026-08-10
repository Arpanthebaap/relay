"""Per-channel tone/format guides, injected into the LLM prompt so a message
lands on the target channel reading like it was written for it — not just
translated and dropped in."""

CHANNEL_GUIDES: dict[str, str] = {
    "telegram": "Casual, personal DM tone. Short sentences. Emoji welcome. No markdown headers.",
    "discord": "Casual but can use Discord markdown (**bold**, `code`) sparingly. Emoji welcome.",
    "slack": "Workplace-casual. Use *bold* / `code` Slack mrkdwn sparingly. Keep it concise.",
    "email": "Slightly more formal. No emoji. Fine to use a short greeting/sign-off if the "
    "message reads like the start or end of a conversation, otherwise just the body.",
    "bluesky": "Public post tone, concise, no private details.",
    "sms": "Very short, plain text only, no emoji-heavy formatting, no markdown.",
    "whatsapp": "Casual, personal DM tone, similar to Telegram. Emoji welcome.",
}

DEFAULT_GUIDE = "Casual, friendly tone. Keep formatting simple."


def guide_for(channel: str) -> str:
    return CHANNEL_GUIDES.get(channel, DEFAULT_GUIDE)
