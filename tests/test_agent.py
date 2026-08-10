from relay.agent import make_handler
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
