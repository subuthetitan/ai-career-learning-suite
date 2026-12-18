"""LLM provider abstraction (Gemini, OpenAI, Anthropic, Ollama) over plain HTTPS via httpx.
Keys are read only from backend environment variables and never logged or returned."""
from __future__ import annotations

import hashlib
import json
import os
import time
from collections import OrderedDict
from typing import Any

import httpx

TIMEOUT = float(os.getenv("SYNAPSE_LLM_TIMEOUT", "30"))
MAX_RETRIES = 2


class ProviderError(RuntimeError):
    """Raised for any failure of a live LLM call. The message never contains the API key."""


class Provider:
    name = "none"
    model = ""

    def __init__(self, client: httpx.Client | None = None):
        self._client = client

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=TIMEOUT)
        return self._client

    def _post(self, url: str, *, headers: dict | None = None, json_body: dict | None = None,
              params: dict | None = None) -> dict:
        last = "unknown error"
        for attempt in range(MAX_RETRIES + 1):
            try:
                r = self.client.post(url, headers=headers, json=json_body, params=params)
                if r.status_code == 429 or r.status_code >= 500:
                    last = f"HTTP {r.status_code} (rate limit or server error)"
                    time.sleep(min(2 ** attempt, 4) * (0.05 if os.getenv("PYTEST_CURRENT_TEST") else 1))
                    continue
                if r.status_code >= 400:
                    raise ProviderError(f"{self.name} request rejected: HTTP {r.status_code}")
                return r.json()
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last = f"network error: {type(e).__name__}"
                time.sleep(0.05 if os.getenv("PYTEST_CURRENT_TEST") else 0.5)
        raise ProviderError(f"{self.name} failed after retries: {last}")

    def complete(self, system: str, prompt: str, json_mode: bool = False) -> str:  # pragma: no cover
        raise NotImplementedError


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, key: str, model: str, client=None):
        super().__init__(client)
        self._key, self.model = key, model

    def complete(self, system, prompt, json_mode=False):
        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        data = self._post(url, headers={"x-goog-api-key": self._key}, json_body=body)
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError("gemini returned an unexpected response shape") from e


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, key: str, model: str, client=None):
        super().__init__(client)
        self._key, self.model = key, model

    def complete(self, system, prompt, json_mode=False):
        body: dict[str, Any] = {"model": self.model, "temperature": 0.3,
                                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        data = self._post("https://api.openai.com/v1/chat/completions",
                          headers={"Authorization": f"Bearer {self._key}"}, json_body=body)
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError("openai returned an unexpected response shape") from e


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, key: str, model: str, client=None):
        super().__init__(client)
        self._key, self.model = key, model

    def complete(self, system, prompt, json_mode=False):
        sys_prompt = system + ("\nRespond with a single valid JSON object only." if json_mode else "")
        body = {"model": self.model, "max_tokens": 1500, "temperature": 0.3, "system": sys_prompt,
                "messages": [{"role": "user", "content": prompt}]}
        data = self._post("https://api.anthropic.com/v1/messages",
                          headers={"x-api-key": self._key, "anthropic-version": "2023-06-01"}, json_body=body)
        try:
            return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
        except (KeyError, TypeError) as e:
            raise ProviderError("anthropic returned an unexpected response shape") from e


class OllamaProvider(Provider):
    name = "ollama"

    def __init__(self, host: str, model: str, client=None):
        super().__init__(client)
        self._host, self.model = host.rstrip("/"), model

    def complete(self, system, prompt, json_mode=False):
        body: dict[str, Any] = {"model": self.model, "stream": False,
                                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if json_mode:
            body["format"] = "json"
        data = self._post(f"{self._host}/api/chat", json_body=body)
        try:
            return data["message"]["content"]
        except (KeyError, TypeError) as e:
            raise ProviderError("ollama returned an unexpected response shape") from e


def detect_provider(env: dict | None = None, client=None) -> Provider | None:
    env = env if env is not None else os.environ
    pref = (env.get("SYNAPSE_PROVIDER") or "").lower()
    cands = []
    g = env.get("GEMINI_API_KEY") or env.get("GOOGLE_API_KEY")
    if g:
        cands.append(("gemini", lambda: GeminiProvider(g, env.get("GEMINI_MODEL", "gemini-2.0-flash"), client)))
    if env.get("OPENAI_API_KEY"):
        cands.append(("openai", lambda: OpenAIProvider(env["OPENAI_API_KEY"], env.get("OPENAI_MODEL", "gpt-4o-mini"), client)))
    if env.get("ANTHROPIC_API_KEY"):
        cands.append(("anthropic", lambda: AnthropicProvider(env["ANTHROPIC_API_KEY"], env.get("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"), client)))
    if env.get("OLLAMA_HOST") or env.get("OLLAMA_MODEL"):
        cands.append(("ollama", lambda: OllamaProvider(env.get("OLLAMA_HOST", "http://localhost:11434"), env.get("OLLAMA_MODEL", "llama3.1"), client)))
    if not cands:
        return None
    for n, f in cands:
        if n == pref:
            return f()
    return cands[0][1]()


class LLMService:
    """Holds the chosen provider, the offline/live switch, a small response cache and call stats."""

    def __init__(self, provider: Provider | None = None):
        self.provider = provider
        self.forced_offline = (os.getenv("SYNAPSE_MODE", "auto").lower() == "offline")
        self._cache: OrderedDict[str, str] = OrderedDict()
        self.calls = 0
        self.failures = 0
        self.last_error: str | None = None

    @property
    def live(self) -> bool:
        return self.provider is not None and not self.forced_offline

    def status(self) -> dict:
        return {
            "mode": "live" if self.live else "offline",
            "provider": self.provider.name if self.provider else None,
            "model": self.provider.model if self.provider else None,
            "configured": self.provider is not None,
            "forced_offline": self.forced_offline,
            "calls": self.calls, "failures": self.failures, "last_error": self.last_error,
            "label": (f"LIVE AI: {self.provider.name} ({self.provider.model})" if self.live else
                      "OFFLINE DEMO MODE: deterministic local content (no LLM calls)"),
            "note": "Live mode has been unit-tested with a mocked HTTP client only; it has not been exercised against a real API in this repository." if self.provider else
                    "No API key found. Add one to .env to enable live mode.",
        }

    def complete(self, system: str, prompt: str, json_mode: bool = False) -> str:
        if not self.live:
            raise ProviderError("live mode is not active")
        key = hashlib.sha256(f"{system}\x00{prompt}\x00{json_mode}".encode()).hexdigest()
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        self.calls += 1
        try:
            out = self.provider.complete(system, prompt, json_mode)  # type: ignore[union-attr]
        except ProviderError as e:
            self.failures += 1
            self.last_error = str(e)
            raise
        self._cache[key] = out
        if len(self._cache) > 64:
            self._cache.popitem(last=False)
        return out

    def complete_json(self, system: str, prompt: str, model_cls):
        """Call the LLM, parse JSON, validate with a Pydantic model. Raises ProviderError on bad output."""
        raw = self.complete(system, prompt, json_mode=True)
        txt = raw.strip()
        if txt.startswith("```"):
            txt = txt.strip("`")
            txt = txt[txt.find("{"):] if "{" in txt else txt
        try:
            return model_cls.model_validate(json.loads(txt))
        except Exception as e:  # noqa: BLE001 - normalise parse/validation failures
            self.failures += 1
            self.last_error = "LLM output failed schema validation"
            raise ProviderError("LLM output failed schema validation") from e


llm = LLMService(detect_provider())
