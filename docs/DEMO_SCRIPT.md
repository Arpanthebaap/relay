# Demo video script (~75 seconds)

Goal: judges should understand what's novel about this within the first 15
seconds, then watch it actually happen live. Don't narrate the code — show
the conversation.

## Setup before recording

- Two phones/windows side by side: **left = Telegram** (as "you"), **right =
  Discord** (as your bridged contact — use a second Discord account or ask a
  friend to be on camera/screen for 20 seconds).
- Terminal window ready in a third pane running `python -m relay.agent`,
  visible but small — just enough to show it's really running, not staged.
- Have `pairs.yaml` open in an editor tab for a 3-second cutaway.

## Shot list

**0:00–0:12 — Cold open, the problem.**
Screen recording, your voice over a static split image: Telegram app on one
side, Discord on the other.
> "My friend only uses Discord. I only use Telegram. We don't share a
> language either — she speaks French, I don't. Normally that's three
> separate problems. I built an agent that makes it zero."

**0:12–0:20 — The reveal.**
Cut to terminal: `python -m relay.agent` running, logs showing
`connected telegram`, `connected discord`.
> "This is Relay, built on Caspian's SDK — one agent identity, wired
> straight into Telegram and Discord, one message handler for both."

**0:20–0:45 — The live moment (this is the whole pitch).**
Split screen, both apps visible simultaneously, real-time:
1. Type on Telegram: **"running 10 min late, sorry!"**
2. Within ~2 seconds, Discord shows: **"j'ai 10 min de retard, désolé !"**
3. Reply on Discord (in French): **"pas de souci, à tout de suite"**
4. Telegram shows: **"no worries, see you soon"**
> (voiceover, quiet, let the messages land) "Not a forward. Translated,
> re-toned for each app, threaded — same conversation, two different
> people, two different apps, two different languages."

**0:45–0:58 — The extra layer.**
Type `/summary` in either chat, show the recap reply.
> "It's not just a pipe either — either side can ask it to recap the
> thread, because it's actually sitting in the conversation, not just
> relaying bytes."

**0:58–1:10 — How it's built (fast, confident, not a code walkthrough).**
Quick screen-share of `pairs.yaml` (3 sec) and `relay/agent.py`'s
`on_message` handler (5 sec).
> "One config file says who's bridged to whom. One handler, using Caspian's
> `send_message` and `initiate` calls, routes every channel — that's the
> whole multi-channel piece, Caspian does the hard part."

**1:10–1:15 — Close.**
> "Relay — one conversation, any two channels, any two languages. Repo's
> linked below."

## Tips

- Do the live-translate shot (0:20–0:45) in as few takes as possible — a
  slightly imperfect real take beats a polished but obviously-edited fake
  one. Judges specifically weight *functional*, not just *polished*.
- Keep captions/subtitles on for the translated lines — makes the "wow"
  legible even muted.
- If Discord/Telegram round-trip latency is inconsistent, do a couple of
  practice runs first so the live shot lands within ~3 seconds each way.
