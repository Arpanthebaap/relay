# Relay

**One conversation. Any two channels. Any two languages.**

Relay lets two people who each live on a different chat app — Telegram,
Discord, Slack, email, whatever — have one continuous conversation. Every
message is translated and rewritten in the target channel's own tone as it
crosses over, so it reads like it was written for that person on that app,
not like a bot forwarded it.

Built for the [Caspian AI Agent Hackathon](https://www.trycaspianai.com/docs/)
on top of [`caspian-sdk`](https://github.com/TryCaspian/caspian-sdk).

## Why this, and not another support bot

Caspian's pitch is "one identity across every channel." Most agents treat
that as plumbing — the same FAQ-answering bot, just reachable from more
places. Relay makes multi-channel identity the *product*: the whole point is
that the agent has a foot on each of two channels at once, and the
interesting part is what happens in between.

Concretely, it solves a real, common problem: the two people you need to
talk to never use the same app. Your grandmother is on WhatsApp. Your
teammate is on Discord. Your client only checks email. Relay is the
translator standing in the middle who never gets tired.

## How it works

```mermaid
sequenceDiagram
    participant A as Person A (Telegram, EN)
    participant Relay as Relay (single on_message handler)
    participant B as Person B (Discord, FR)

    A->>Relay: "running 10 min late, sorry!"
    Relay->>Relay: translate EN->FR + adapt tone for Discord
    Relay->>B: "j'ai 10 min de retard, désolé !"
    B->>Relay: "pas de souci, à tout de suite"
    Relay->>Relay: translate FR->EN + adapt tone for Telegram
    Relay->>A: "no worries, see you soon"
```

One `caspian_sdk` connection per channel, one `@client.on_message` handler
for all of them (the hackathon's "single handler" requirement is inherent to
how Caspian works, not bolted on). A small config file (`pairs.yaml`)
declares who's bridged to whom, in which languages, with which tone. A
lightweight JSON store remembers which conversation on channel A maps to
which conversation on channel B, so the thread survives a process restart
instead of re-introducing itself every time.

```
relay/
  config.py    # loads pairs.yaml
  routing.py   # matches an inbound message to a pair + endpoint
  store.py     # persists conversation_id <-> conversation_id links
  styles.py    # per-channel tone/format guide, fed into the LLM prompt
  llm.py       # translate + tone-adapt a message (Claude; swap trivially)
  agent.py     # wires it all to caspian_sdk.CommClient
```

### Bonus: it's not a dumb pipe

Either side can type `/summary` and Relay replies with a quick recap of the
thread, pulled straight from Caspian's conversation history
(`client.list_messages`) — a small proof that this is an agent sitting in
the loop, not just a relay wire.

## Try it locally first, with zero accounts

Want to see it work before wiring up real Telegram/Discord bots? There's a
local, no-credentials-needed demo that runs the exact same
`relay.agent.make_handler` against an in-memory fake client instead of real
channels — a two-pane chat UI in your browser standing in for two people on
two different apps.

```bash
pip install -r requirements-demo.txt
python demo/local_server.py
```

Open <http://localhost:5055>, type as "Person A," watch it appear
instantly on "Person B"'s side (and back). Add `GEMINI_API_KEY` to `.env`
first to see live EN↔FR translation (Gemini has a free tier — grab a key at
[aistudio.google.com/apikey](https://aistudio.google.com/apikey)); without
one, messages relay through unmodified so you can still see the
routing/threading work.

## Quickstart

```bash
git clone <this-repo>
cd caspian-relay
pip install -r requirements.txt
cp .env.example .env
cp pairs.example.yaml pairs.yaml
```

1. **Caspian sandbox key** (no signup needed for free channels):
   ```bash
   curl -s -X POST https://api.trycaspianai.com/v1/projects/sandbox \
     -H 'Content-Type: application/json' -d '{"name":"relay-agent"}'
   ```
   Put the returned `api_key` in `.env` as `CASPIAN_API_KEY`.

2. **Telegram bot token**: message [@BotFather](https://t.me/BotFather) on
   Telegram, `/newbot`, copy the token into `.env`.

3. **Discord bot token**: [Discord Developer
   Portal](https://discord.com/developers/applications) → New Application →
   Bot → Reset Token → enable "Message Content Intent" → copy into `.env`.

4. **An LLM key** (powers the translate/tone-adapt step) — put it in `.env`.
   Gemini has a free tier: grab a key at
   [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and set
   `GEMINI_API_KEY`. (Claude works too — set `ANTHROPIC_API_KEY` instead;
   Relay prefers Gemini automatically if both are set.) Without either,
   Relay still runs — messages pass through unmodified — useful for
   smoke-testing channel wiring.

5. Edit `pairs.yaml` with the two real chat/user ids you want bridged (see
   comments in `pairs.example.yaml` for how to find them).

6. Run it:
   ```bash
   python -m relay.agent
   ```

Message the Telegram bot from person A's account; it shows up, translated
and re-toned, as a DM from the Discord bot to person B — and back again.

## Testing without any real credentials

```bash
pip install -r requirements-dev.txt
pytest
```

The test suite mocks the Caspian client and the LLM call, so it exercises
the actual routing/threading logic (first message → `initiate()`, follow-ups
→ `send_message()` on the linked conversation, replies flowing back the
other direction) without needing any API keys.

## Extending

- Add a third channel to a person by giving them a second pair — Relay
  doesn't hardcode "exactly two channels total," only "each pair bridges
  two channels," so a group of people spread across three+ apps works by
  composing pairs.
- Swap the LLM in `relay/llm.py` — it's one function, `translate_and_adapt`.
- Add a channel: write a `_connect_x(client)` function and register it in
  `CHANNEL_CONNECTORS` in `relay/agent.py`. Every channel `caspian_sdk`
  supports (Slack, email, Bluesky, GitHub, Zulip, WhatsApp, ...) works the
  same way, since the handler is channel-agnostic by construction.

## Hackathon requirements checklist

- [x] Uses `caspian-sdk` (Python) as the only channel integration layer.
- [x] Runs on at least two supported channels (Telegram + Discord by
      default; email/Slack connectors included and swappable via
      `pairs.yaml`).
- [x] Single `@client.on_message` handler routes every channel.
- [x] Public repo, runnable, tested.
