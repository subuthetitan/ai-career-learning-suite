"""Provider abstraction. Offline mode -> complete_json returns None and callers use deterministic paths."""
from __future__ import annotations
import os, json, time, hashlib
import httpx
from pydantic import BaseModel, ValidationError

TIMEOUT = float(os.environ.get("IC_LLM_TIMEOUT", "30"))
_cache: dict[str, dict] = {}
_last_error: str | None = None
_client_factory = None  # tests may inject a fake: callable(provider, system, user) -> str


def _key(*names):
    for n in names:
        v = os.environ.get(n)
        if v:
            return v
    return None


def provider() -> str | None:
    forced = os.environ.get("IC_PROVIDER", "").lower()
    if forced == "offline":
        return None
    if _client_factory:
        return "fake"
    if _key("GEMINI_API_KEY", "GOOGLE_API_KEY") and forced in ("", "gemini"):
        return "gemini"
    if _key("OPENAI_API_KEY") and forced in ("", "openai"):
        return "openai"
    if _key("ANTHROPIC_API_KEY") and forced in ("", "anthropic"):
        return "anthropic"
    if os.environ.get("OLLAMA_MODEL") and forced in ("", "ollama"):
        return "ollama"
    return None


def is_live() -> bool:
    return provider() is not None


def status() -> dict:
    p = provider()
    return {"mode": "live" if p else "offline", "provider": p or "none (offline demo mode)", "last_error": _last_error}


def _raw_call(p: str, system: str, user: str) -> str:
    if p == "fake":
        return _client_factory(p, system, user)
    if p == "gemini":
        model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
        r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                       headers={"x-goog-api-key": _key("GEMINI_API_KEY", "GOOGLE_API_KEY")}, timeout=TIMEOUT,
                       json={"systemInstruction": {"parts": [{"text": system}]},
                             "contents": [{"role": "user", "parts": [{"text": user}]}],
                             "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}})
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    if p == "openai":
        r = httpx.post("https://api.openai.com/v1/chat/completions", timeout=TIMEOUT,
                       headers={"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
                       json={"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "temperature": 0.3,
                             "response_format": {"type": "json_object"},
                             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    if p == "anthropic":
        r = httpx.post("https://api.anthropic.com/v1/messages", timeout=TIMEOUT,
                       headers={"x-api-key": _key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
                       json={"model": os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"), "max_tokens": 1500,
                             "system": system, "messages": [{"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    if p == "ollama":
        r = httpx.post(os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/chat", timeout=TIMEOUT * 3,
                       json={"model": os.environ["OLLAMA_MODEL"], "stream": False, "format": "json",
                             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["message"]["content"]
    raise RuntimeError("unknown provider")


def _extract_json(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("\n") + 1:] if "\n" in text else text
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])


def complete_json(schema: type[BaseModel], system: str, user: str, retries: int = 1):
    """Returns a validated schema instance, or None when offline OR when the call failed
    (callers then use the deterministic path and must label output accordingly).
    Failures are recorded in status()['last_error']; never silently pretends to be live."""
    global _last_error
    p = provider()
    if not p:
        return None
    ck = hashlib.sha1((p + schema.__name__ + system + user).encode()).hexdigest()
    if ck in _cache:
        return schema.model_validate(_cache[ck])
    for attempt in range(retries + 1):
        try:
            data = _extract_json(_raw_call(p, system, user))
            obj = schema.model_validate(data)
            _cache[ck] = obj.model_dump()
            _last_error = None
            return obj
        except httpx.HTTPStatusError as e:
            _last_error = f"{p}: HTTP {e.response.status_code}"
            if e.response.status_code == 429:
                time.sleep(1.5 * (attempt + 1))
        except (ValidationError, ValueError, KeyError, httpx.HTTPError) as e:
            _last_error = f"{p}: {type(e).__name__}"
        except Exception as e:  # noqa
            _last_error = f"{p}: {type(e).__name__}"
    return None
