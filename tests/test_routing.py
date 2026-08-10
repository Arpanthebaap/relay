from types import SimpleNamespace

from relay.config import Endpoint, Pair
from relay.routing import match_endpoint, sender_key


def make_pair(a_identity=None, b_identity="999"):
    return Pair(
        name="alex-marie",
        translate=True,
        a=Endpoint(channel="telegram", recipient="555", identity=a_identity, language="en", style="casual"),
        b=Endpoint(channel="discord", recipient="999", identity=b_identity, language="fr", style="friendly"),
    )


def msg(channel, sender):
    return SimpleNamespace(channel=channel, sender=sender)


def test_sender_key_dict_variants():
    assert sender_key(msg("telegram", {"id": "123"})) == "123"
    assert sender_key(msg("telegram", {"address": "a@b.com"})) == "a@b.com"
    assert sender_key(msg("telegram", {"handle": "@bob"})) == "@bob"
    assert sender_key(msg("telegram", None)) is None


def test_match_endpoint_no_identity_filter_falls_back():
    pair = make_pair(a_identity=None)
    result = match_endpoint([pair], msg("telegram", {"id": "anything"}))
    assert result is not None
    matched_pair, endpoint = result
    assert matched_pair is pair
    assert endpoint is pair.a


def test_match_endpoint_identity_filter_matches():
    pair = make_pair(b_identity="999")
    result = match_endpoint([pair], msg("discord", {"id": "999"}))
    assert result == (pair, pair.b)


def test_match_endpoint_identity_filter_rejects_other_sender_without_fallback():
    pair = make_pair(b_identity="999")
    # A discord message from someone else with an identity-restricted endpoint
    # and no unrestricted endpoint on that channel should not match.
    result = match_endpoint([pair], msg("discord", {"id": "111"}))
    assert result is None


def test_match_endpoint_unknown_channel_returns_none():
    pair = make_pair()
    result = match_endpoint([pair], msg("slack", {"id": "1"}))
    assert result is None
