"""Local, no-credentials-needed demo of Relay's actual routing/threading/
translate logic — a two-pane chat UI in your browser standing in for two
real chat apps.

This does NOT talk to Caspian, Telegram, or Discord. It runs the exact same
`relay.agent.make_handler` used in production against a fake in-memory
client, so what you see here is the real handler logic, not a reimplementation.

Run:
    pip install -r requirements-demo.txt
    python demo/local_server.py
Then open http://localhost:5055
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

from dotenv import load_dotenv
from flask import Flask, jsonify, request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from relay.agent import make_handler  # noqa: E402
from relay.config import Endpoint, Pair  # noqa: E402
from relay.store import ThreadStore  # noqa: E402

load_dotenv()

PAIR = Pair(
    name="demo",
    translate=True,
    a=Endpoint(channel="demo-a", recipient="person-a", identity="person-a", language="en", style="casual, warm"),
    b=Endpoint(channel="demo-b", recipient="person-b", identity="person-b", language="fr", style="casual, friendly"),
)
CONVERSATIONS = {"a": "local-a", "b": "local-b"}
CONV_TO_SIDE = {v: k for k, v in CONVERSATIONS.items()}

messages: dict[str, list[dict]] = {"a": [], "b": []}


class FakeClient:
    """Stands in for caspian_sdk.CommClient: same method surface, delivers
    into the in-memory `messages` log instead of a real channel."""

    def send_message(self, conversation_id, text=None, html=None):
        side = CONV_TO_SIDE[conversation_id]
        messages[side].append({"text": text, "kind": "received"})
        return {"id": f"msg-{len(messages[side])}"}

    def initiate(self, connection_id, recipient, text):
        side = "a" if connection_id == "conn-demo-a" else "b"
        messages[side].append({"text": text, "kind": "received"})
        return {"conversation_id": CONVERSATIONS[side]}

    def list_messages(self, conversation_id):
        side = CONV_TO_SIDE[conversation_id]
        return [{"text": m["text"]} for m in messages[side]]


client = FakeClient()
store = ThreadStore(os.path.join(os.path.dirname(__file__), ".demo_threads.json"))
connections = {"demo-a": "conn-demo-a", "demo-b": "conn-demo-b"}
handler = make_handler(client, [PAIR], connections, store)

app = Flask(__name__)


def _make_message(side: str, text: str):
    other_side = "b" if side == "a" else "a"

    def reply(text=None, html=None):
        messages[side].append({"text": text, "kind": "system"})

    return SimpleNamespace(
        text=text,
        channel=f"demo-{side}",
        sender={"id": f"person-{side}"},
        conversation_id=CONVERSATIONS[side],
        reply=reply,
    ), other_side


@app.post("/send")
def send():
    data = request.get_json(force=True)
    side = data.get("side")
    text = (data.get("text") or "").strip()
    if side not in ("a", "b") or not text:
        return jsonify({"error": "bad request"}), 400

    messages[side].append({"text": text, "kind": "sent"})
    message, _ = _make_message(side, text)
    handler(message)
    return jsonify({"ok": True})


@app.get("/poll")
def poll():
    side = request.args.get("side")
    if side not in ("a", "b"):
        return jsonify({"error": "bad request"}), 400
    return jsonify(
        {
            "messages": messages[side],
            "translate_live": bool(
                os.environ.get("GEMINI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
            ),
        }
    )


@app.get("/")
def index():
    return INDEX_HTML


INDEX_HTML = """<!doctype html>
<html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Relay — local demo</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: -apple-system, Segoe UI, sans-serif; margin: 0; padding: 24px;
         background: #0d1117; color: #e6edf3; }
  h1 { font-size: 20px; margin: 0 0 4px; }
  p.sub { color: #8b949e; margin: 0 0 20px; font-size: 14px; }
  .banner { background: #3d2f0b; border: 1px solid #7a5c00; color: #e3b341;
            padding: 8px 12px; border-radius: 6px; font-size: 13px; margin-bottom: 16px; display: none; }
  .panes { display: flex; gap: 16px; flex-wrap: wrap; }
  .pane { flex: 1; min-width: 300px; background: #161b22; border: 1px solid #30363d;
          border-radius: 10px; display: flex; flex-direction: column; height: 70vh; }
  .pane-head { padding: 12px 16px; border-bottom: 1px solid #30363d; font-weight: 600; }
  .pane-head small { display: block; font-weight: 400; color: #8b949e; }
  .log { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
  .bubble { max-width: 80%; padding: 8px 12px; border-radius: 12px; font-size: 14px; line-height: 1.4; }
  .sent { align-self: flex-end; background: #1f6feb; color: white; }
  .received { align-self: flex-start; background: #21262d; }
  .system { align-self: center; background: transparent; color: #8b949e; font-size: 12px; font-style: italic; }
  .composer { display: flex; padding: 10px; gap: 8px; border-top: 1px solid #30363d; }
  .composer input { flex: 1; padding: 10px; border-radius: 8px; border: 1px solid #30363d;
                     background: #0d1117; color: #e6edf3; }
  .composer button { padding: 10px 16px; border-radius: 8px; border: none; background: #238636;
                      color: white; font-weight: 600; cursor: pointer; }
</style>
</head>
<body>
  <h1>Relay — local demo</h1>
  <p class="sub">Two people, two "channels" (standing in for Telegram + Discord), one bridge. This runs the real relay.agent handler in-process — no external accounts needed.</p>
  <div class="banner" id="banner">No GEMINI_API_KEY / ANTHROPIC_API_KEY set — messages are relayed as-is, untranslated. Add one to .env to see live EN&lt;-&gt;FR translation.</div>
  <div class="panes">
    <div class="pane">
      <div class="pane-head">Person A <small>demo-a &middot; speaks English</small></div>
      <div class="log" id="log-a"></div>
      <div class="composer">
        <input id="input-a" placeholder="Type as Person A..." autocomplete="off">
        <button onclick="send('a')">Send</button>
      </div>
    </div>
    <div class="pane">
      <div class="pane-head">Person B <small>demo-b &middot; speaks French</small></div>
      <div class="log" id="log-b"></div>
      <div class="composer">
        <input id="input-b" placeholder="Type as Person B..." autocomplete="off">
        <button onclick="send('b')">Send</button>
      </div>
    </div>
  </div>
<script>
async function send(side) {
  const input = document.getElementById('input-' + side);
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  await fetch('/send', { method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ side, text }) });
  poll(side);
}
async function poll(side) {
  const res = await fetch('/poll?side=' + side);
  const data = await res.json();
  document.getElementById('banner').style.display = data.translate_live ? 'none' : 'block';
  const log = document.getElementById('log-' + side);
  log.innerHTML = data.messages.map(m =>
    '<div class="bubble ' + m.kind + '">' + m.text.replace(/</g, '&lt;') + '</div>'
  ).join('');
  log.scrollTop = log.scrollHeight;
}
['a', 'b'].forEach(side => {
  document.getElementById('input-' + side).addEventListener('keydown', e => {
    if (e.key === 'Enter') send(side);
  });
  setInterval(() => poll(side), 700);
  poll(side);
});
</script>
</body></html>"""


if __name__ == "__main__":
    print("[relay-demo] open http://localhost:5055")
    app.run(port=5055, debug=False)
