"""One-off diagnostic: validate each credential in .env independently so a
failure points at exactly which key is bad, instead of one opaque error from
the full agent. Not part of the submission's runtime path.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()


def check_gemini():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        print("[gemini] SKIP — no GEMINI_API_KEY set")
        return
    try:
        from google import genai

        client = genai.Client(api_key=key)
        response = client.models.generate_content(model="gemini-2.5-flash", contents="Reply with just: OK")
        print(f"[gemini] OK — model replied: {response.text!r}")
    except Exception as e:
        print(f"[gemini] FAIL — {type(e).__name__}: {e}")


def check_caspian_telegram():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("[telegram] SKIP — no TELEGRAM_BOT_TOKEN set")
        return
    try:
        from caspian_sdk import CommClient

        client = CommClient()
        result = client.connect_telegram(bot_token=token)
        print(f"[telegram] OK — connection_id={result.get('id')}")
    except Exception as e:
        print(f"[telegram] FAIL — {type(e).__name__}: {e}")


def check_caspian_discord():
    token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        print("[discord] SKIP — no DISCORD_BOT_TOKEN set")
        return
    try:
        from caspian_sdk import CommClient

        client = CommClient()
        result = client.connect_discord(bot_token=token)
        print(f"[discord] OK — connection_id={result.get('id')}")
    except Exception as e:
        print(f"[discord] FAIL — {type(e).__name__}: {e}")


if __name__ == "__main__":
    if not os.environ.get("CASPIAN_API_KEY"):
        print("[caspian] FAIL — no CASPIAN_API_KEY set in .env, stopping.")
        sys.exit(1)
    check_gemini()
    check_caspian_telegram()
    check_caspian_discord()
