"""Relay agent: one caspian_sdk handler, bridging N configured pairs of
people across two different channels each — translating and tone-adapting
every message as it crosses over.

Run:
    python -m relay.agent
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

from relay.config import Pair, channels_in_use, default_pairs_path, load_pairs
from relay.llm import translate_and_adapt
from relay.routing import match_endpoint
from relay.store import ThreadStore

load_dotenv()


def _connect_telegram(client):
    return client.connect_telegram(bot_token=os.environ["TELEGRAM_BOT_TOKEN"])


def _connect_discord(client):
    return client.connect_discord(bot_token=os.environ["DISCORD_BOT_TOKEN"])


def _connect_email(client):
    return client.connect_email()


def _connect_slack(client):
    return client.install_slack(display_name="Relay")


CHANNEL_CONNECTORS = {
    "telegram": _connect_telegram,
    "discord": _connect_discord,
    "email": _connect_email,
    "slack": _connect_slack,
}


def connect_channels(client, pairs: list[Pair]) -> dict[str, str]:
    """Connects every channel referenced by the configured pairs once, and
    returns {channel_name: connection_id} for use by initiate()."""
    connections: dict[str, str] = {}
    for channel in channels_in_use(pairs):
        connector = CHANNEL_CONNECTORS.get(channel)
        if connector is None:
            raise ValueError(
                f"pairs.yaml references channel '{channel}' with no connector "
                f"wired up in agent.py — add one (see CHANNEL_CONNECTORS)."
            )
        result = connector(client)
        connections[channel] = result["id"]
        print(f"[relay] connected {channel} -> connection_id={result['id']} address={result.get('address')}")
    return connections


def build_summary(client, conversation_id: str) -> str:
    messages = client.list_messages(conversation_id)
    lines = [m.get("text", "") for m in messages[-10:] if m.get("text")]
    if not lines:
        return "Nothing to summarize yet."
    return "Recent messages:\n" + "\n".join(f"- {line}" for line in lines)


def make_handler(client, pairs: list[Pair], connections: dict[str, str], store: ThreadStore):
    from caspian_sdk import CommError

    def handle(message):
        text = message.text or ""

        if text.strip().lower() in ("/summary", "summary"):
            message.reply(build_summary(client, message.conversation_id))
            return

        match = match_endpoint(pairs, message)
        if match is None:
            message.reply(
                "This chat isn't wired to a bridge yet — check pairs.yaml."
            )
            return
        pair, source = match
        target = pair.other(source)

        adapted = translate_and_adapt(
            text,
            source_language=source.language,
            target_language=target.language,
            target_channel=target.channel,
            target_style=target.style,
            translate=pair.translate,
        )

        linked_conversation_id = store.get(message.conversation_id)
        if linked_conversation_id:
            client.send_message(linked_conversation_id, text=adapted)
            return

        try:
            result = client.initiate(
                connection_id=connections[target.channel],
                recipient=target.recipient,
                text=adapted,
            )
        except CommError:
            # Most commonly: the target channel doesn't allow cold-starting a
            # conversation (e.g. Telegram bots can't message a user who has
            # never messaged them first — a platform rule, not a bug). Once
            # the other person sends one message to their own channel, this
            # pair's conversations exist and future sends use send_message()
            # instead, which doesn't need the initiate capability.
            message.reply(
                f"Couldn't reach the other side yet — ask them to send one "
                f"message on {target.channel} first, then try again."
            )
            return
        store.link(message.conversation_id, result["conversation_id"])

    return handle


def main():
    from caspian_sdk import CommClient

    pairs = load_pairs(default_pairs_path())
    client = CommClient()
    connections = connect_channels(client, pairs)
    store = ThreadStore()

    client.on_message(make_handler(client, pairs, connections, store))

    print(f"[relay] bridging {len(pairs)} pair(s) across {sorted(channels_in_use(pairs))}")
    client.listen()


if __name__ == "__main__":
    main()
