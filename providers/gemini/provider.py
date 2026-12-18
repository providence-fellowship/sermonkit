"""Google Gemini: a language model the kit asks itself, in the agent's place.

The way "key" sends a step's instructions and material to Gemini's generateContent
address with a key, and hands back the reply. The key is read from GEMINI_API_KEY (the
environment, or .env), or put on the request by an agent's own secure store when
`credential` names it there. It is never printed, and never written anywhere by this
code.
"""

from __future__ import annotations

import base64
import json
import sys
import time
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com/v1beta/models"
HOSTS = ["generativelanguage.googleapis.com"]
KEY_NAME = "GEMINI_API_KEY"
# Where one agent's secure store keeps the code that puts a stored key on a request.
MUSE_HELPER = "/opt/muse/skills/custom-connector-setup/bin"
TRIES = 4


def authorise(request: urllib.request.Request, settings: dict) -> None:
    """Put the key on a request, from wherever this machine keeps it."""
    credential = settings.get("credential") or ""
    if credential:
        sys.path.insert(0, MUSE_HELPER)
        try:
            from dynamic_credentials import add_surrogate_to_request
        except ImportError:
            raise SystemExit(f"'credential' is set to {credential!r}, which is for an agent with a secure store of its own, and this "
                             f"machine has none this code knows. Remove it from config/gemini.toml and set {KEY_NAME} instead.") from None
        add_surrogate_to_request(request, credential, allowed_hosts=HOSTS)
        return
    from kit.settings import secret

    key = secret(KEY_NAME)
    if not key:
        raise SystemExit(f"{KEY_NAME} is not set, so Gemini cannot be asked. Make a free key at aistudio.google.com and put it "
                         "in .env or the machine's environment.")
    request.add_header("x-goog-api-key", key)


def ask(settings: dict, path: str, body: dict | None = None, timeout: int = 180) -> dict:
    """One request to Gemini, tried again when it is busy."""
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(TRIES):
        request = urllib.request.Request(f"{API}{path}", data=data, method="POST" if data else "GET",
                                         headers={"Content-Type": "application/json"})
        authorise(request, settings)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as err:
            detail = err.read().decode(errors="replace")[:500]
            if err.code in (429, 500, 503) and attempt < TRIES - 1:
                time.sleep(20 * (attempt + 1))
                continue
            hint = {400: " If it speaks of the key, the key is wrong.", 403: " The key was refused: it was withdrawn, or is for another project.",
                    404: " There is no such model: check 'model'."}.get(err.code, "")
            raise SystemExit(f"Gemini answered {err.code}.{hint} {detail}") from None
        except (urllib.error.URLError, TimeoutError) as err:
            raise SystemExit(f"Gemini could not be reached ({getattr(err, 'reason', err)}).") from None
    raise SystemExit("Gemini stayed busy; try again later.")


# The way "key" -----------------------------------------------------------------------


def key_answering_answer(settings: dict, system: str = "", prompt: str = "", image=None, model: str = "", log=print, **_) -> dict:
    model = model or settings.get("model") or "gemini-4-hydrogen"
    parts = [{"text": prompt}]
    if image:
        mime, data = image
        parts.insert(0, {"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode()}})
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.3},
    }
    said = ask(settings, f"/{model}:generateContent", body)
    try:
        parts = said["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise SystemExit(f"Gemini sent no answer: {json.dumps(said)[:300]}") from None
    text = " ".join(p["text"] for p in parts if "text" in p and not p.get("thought")).strip()
    return {"text": text, "model": model}


def key_check(settings: dict) -> str:
    """Ask Gemini about the model chosen. Reads; sends no job and changes nothing."""
    model = settings.get("model") or "gemini-4-hydrogen"
    about = ask(settings, f"/{model}", timeout=60)
    return f"the key works, and the model {about.get('displayName') or model} ({model}) is there to ask"
