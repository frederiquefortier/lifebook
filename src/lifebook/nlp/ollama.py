"""Thin client for a local Ollama server. Nothing here reaches the internet.

One place for the endpoint and the default model, shared by every nlp client so the
model choice is changed in a single spot.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"


class OllamaError(RuntimeError):
    """Raised when the local server can't be reached (not running, or model missing)."""


def chat(
    system: str,
    user: str,
    *,
    model: str = MODEL,
    fmt: str | None = None,
    num_ctx: int = 8192,
    temperature: float = 0.0,
) -> str:
    """Send one system+user turn to the local model and return the reply text.

    Pass fmt="json" to make Ollama guarantee valid JSON back. Raises OllamaError if the
    server is unreachable, so callers can stop cleanly and resume later.
    """
    payload = {
        "model": model,
        "stream": False,
        # qwen3 and other reasoning models default to emitting a long <think> block
        # before answering, which is slow on CPU and can corrupt fmt="json". Turn it off.
        "think": False,
        "options": {"temperature": temperature, "num_ctx": num_ctx},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if fmt:
        payload["format"] = fmt
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request) as response:
            body = json.loads(response.read())
    except urllib.error.URLError as exc:
        raise OllamaError(
            f"Impossible de joindre Ollama sur {OLLAMA_URL}.\n"
            f"Vérifie qu'il tourne (ollama serve) et que le modèle est présent "
            f"(ollama pull {model})."
        ) from exc
    return body["message"]["content"]
