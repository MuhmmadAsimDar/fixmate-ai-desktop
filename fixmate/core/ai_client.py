"""Connects FixMate AI to the Groq API. Uses only the standard library."""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-20b"


def app_folder():
    """Folder holding the .exe, or app.py when run from source."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]


def load_api_key():
    """Read the key from GROQ_API_KEY, or else from api_key.txt."""
    key = os.environ.get("GROQ_API_KEY", "").strip()
    key_file = app_folder() / "api_key.txt"
    if not key and key_file.exists():
        key = key_file.read_text(encoding="utf-8-sig").strip()
    if not key.startswith("gsk_") or len(key.split()) != 1:
        raise RuntimeError(f"Put only your Groq key (it starts with gsk_) in {key_file}")
    return key


def ask_ai(report, question="What problems do you see, and how do I fix them?"):
    """Send the computer report and a question, and return the answer text."""
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a PC repair assistant. Answer in simple steps. Only report problems the data shows. Never guess."},
            {"role": "user", "content": f"{question}\n\nComputer report:\n{report}"},
        ],
    }
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {load_api_key()}",
            "User-Agent": "FixMate-AI/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return "AI advice can be wrong. Check before following it.\n\n" + json.load(response)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"API error {error.code}: {detail}") from error
    except OSError as error:
        raise RuntimeError(f"Could not reach Groq: {error}") from error
