from caspian_sdk import CommError

from relay.agent import connect_channels, make_handler
from relay.config import Endpoint, Pair
from relay.store import ThreadStore


class FakeMessage:
    def __init__(self, channel, sender, text, conversation_id):
        self.channel = channel
        self.sender = sender
        self.text = text
        self.conversation_id = conversation_id
        self.replies = []

    def reply(self, text=None, html=None):
        self.replies.append(text)


class FakeClient:
    def __init__(self):
        self.sent = []  # list of (conversation_id, text)
        self.initiated = []  # list of (connection_id, recipient, text)
        self._next_conv_id = 0

    def send_message(self, conversation_id, text=None, html=None):
        self.sent.append((conversation_id, text))
        return {"id": "msg-x"}

    def initiate(self, connection_id, recipient, text):
        self._next_conv_id += 1
        conv_id = f"conv-target-{self._next_conv_id}"
        self.initiated.append((connection_id, recipient, text))
        return {"conversation_id": conv_id}

    def list_messages(self, conversation_id):
        return [{"text": "hi"}, {"text": "how are you"}]


def make_test_pair():
    return Pair(
        name="alex-marie",
        translate=False,  # keep tests independent of the LLM/network
        a=Endpoint(channel="telegram", recipient="555", identity=None, language="en", style="casual"),
        b=Endpoint(channel="discord", recipient="999", identity=None, language="en", style="casual"),
    )


def test_first_message_initiates_and_links(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))

    handler = make_handler(client, [pair], connections, store)
    handler(FakeMessage("telegram", {"id": "555"}, "hello marie", "conv-source-1"))

    assert client.initiated == [("conn-dc", "999", "hello marie")]
    assert client.sent == []
    assert store.get("conv-source-1") == "conv-target-1"
    assert store.get("conv-target-1") == "conv-source-1"


def test_second_message_reuses_linked_conversation(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))
    handler = make_handler(client, [pair], connections, store)

    handler(FakeMessage("telegram", {"id": "555"}, "first", "conv-source-1"))
    handler(FakeMessage("telegram", {"id": "555"}, "second", "conv-source-1"))

    assert len(client.initiated) == 1
    assert client.sent == [("conv-target-1", "second")]


def test_reply_flows_back_the_other_direction(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))
    handler = make_handler(client, [pair], connections, store)

    handler(FakeMessage("telegram", {"id": "555"}, "hello", "conv-source-1"))
    # Marie replies from Discord, in the conversation Caspian created for her side.
    handler(FakeMessage("discord", {"id": "999"}, "salut", "conv-target-1"))

    assert client.sent == [("conv-source-1", "salut")]


def test_unconfigured_chat_gets_a_helpful_reply(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))
    handler = make_handler(client, [pair], connections, store)

    msg = FakeMessage("slack", {"id": "1"}, "hi", "conv-x")
    handler(msg)

    assert client.sent == []
    assert client.initiated == []
    assert len(msg.replies) == 1


def test_summary_command(monkeypatch, tmp_path):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))
    handler = make_handler(client, [pair], connections, store)

    msg = FakeMessage("telegram", {"id": "555"}, "/summary", "conv-source-1")
    handler(msg)

    assert len(msg.replies) == 1
    assert "hi" in msg.replies[0]


class FakeConnectClient:
    """caspian_sdk's connect_* calls really return {"id": ..., "address": ...},
    not {"connection_id": ...} — regression test for that field-name mismatch."""

    def connect_telegram(self, bot_token=None, **kwargs):
        return {"id": "conn_tg_real", "channel": "telegram", "address": "@bot"}

    def connect_discord(self, bot_token=None, **kwargs):
        return {"id": "conn_dc_real", "channel": "discord", "address": "#bot"}


def test_initiate_failure_gives_helpful_reply_instead_of_crashing(monkeypatch, tmp_path):
    """Telegram connections don't grant `initiate` (Telegram won't let a bot
    cold-message someone who's never messaged it first) — confirmed against
    the real API. The handler must not crash or silently drop the message."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    pair = make_test_pair()
    client = FakeClient()

    def failing_initiate(connection_id, recipient, text):
        raise CommError(422, "Connection does not grant 'initiate'")

    client.initiate = failing_initiate
    connections = {"telegram": "conn-tg", "discord": "conn-dc"}
    store = ThreadStore(str(tmp_path / "threads.json"))
    handler = make_handler(client, [pair], connections, store)

    msg = FakeMessage("telegram", {"id": "555"}, "hello", "conv-source-1")
    handler(msg)

    assert client.sent == []
    assert len(msg.replies) == 1
    assert "discord" in msg.replies[0]
    assert store.get("conv-source-1") is None


def test_connect_channels_reads_id_field(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "fake-tg-token")
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "fake-dc-token")

    pair = make_test_pair()
    connections = connect_channels(FakeConnectClient(), [pair])

    assert connections == {"telegram": "conn_tg_real", "discord": "conn_dc_real"}
