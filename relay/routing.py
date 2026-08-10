"""Matches an inbound message to a configured bridge pair + endpoint."""

from __future__ import annotations

from relay.config import Endpoint, Pair


def sender_key(message) -> str | None:
    """Best-effort extraction of a comparable identity string from message.sender.

    `message.sender` is documented as "address/handle/user id, channel-specific" —
    a dict whose exact keys vary per channel, so we try the common ones in order.
    """
    sender = getattr(message, "sender", None)
    if sender is None:
        return None
    if isinstance(sender, str):
        return sender
    if isinstance(sender, dict):
        for key in ("id", "address", "handle", "user_id", "username"):
            value = sender.get(key)
            if value:
                return str(value)
        return str(sender) if sender else None
    return str(sender)


def match_endpoint(pairs: list[Pair], message) -> tuple[Pair, Endpoint] | None:
    """Find the (pair, source_endpoint) that an inbound message belongs to.

    A candidate endpoint matches when the channel matches and either it has no
    `identity` filter (single-pair-per-channel setups) or the identity matches
    the message's sender.
    """
    channel = getattr(message, "channel", None)
    sender = sender_key(message)

    fallback: tuple[Pair, Endpoint] | None = None
    for pair in pairs:
        for endpoint in (pair.a, pair.b):
            if endpoint.channel != channel:
                continue
            if endpoint.identity is None:
                if fallback is None:
                    fallback = (pair, endpoint)
                continue
            if sender is not None and endpoint.identity == sender:
                return (pair, endpoint)
    return fallback
