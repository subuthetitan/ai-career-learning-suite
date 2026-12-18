import json

import httpx
import pytest

from app import providers
from app.providers import LLMService, ProviderError, detect_provider
from app.services import tutor, exam
from pydantic import BaseModel


def mk(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_detect_provider_precedence_and_none():
    assert detect_provider({}) is None
    assert detect_provider({"OPENAI_API_KEY": "k"}).name == "openai"
    assert detect_provider({"GOOGLE_API_KEY": "k", "OPENAI_API_KEY": "k"}).name == "gemini"
    assert detect_provider({"GEMINI_API_KEY": "k", "OPENAI_API_KEY": "k", "SYNAPSE_PROVIDER": "openai"}).name == "openai"
    assert detect_provider({"OLLAMA_MODEL": "llama3"}).name == "ollama"


@pytest.mark.parametrize("name,payload,extract", [
    ("gemini", {"candidates": [{"content": {"parts": [{"text": "hi"}]}}]}, None),
    ("openai", {"choices": [{"message": {"content": "hi"}}]}, None),
    ("anthropic", {"content": [{"type": "text", "text": "hi"}]}, None),
    ("ollama", {"message": {"content": "hi"}}, None),
])
def test_each_provider_parses_and_never_leaks_key(name, payload, extract):
    seen = {}

    def handler(req: httpx.Request):
        seen["url"], seen["headers"], seen["body"] = str(req.url), dict(req.headers), req.content.decode()
        return httpx.Response(200, json=payload)
    env = {"GEMINI_API_KEY": "SECRET-KEY", "OPENAI_API_KEY": "SECRET-KEY", "ANTHROPIC_API_KEY": "SECRET-KEY", "OLLAMA_MODEL": "m",
           "SYNAPSE_PROVIDER": name}
    p = detect_provider(env, client=mk(handler))
    assert p.name == name
    assert p.complete("sys", "hello") == "hi"
    assert "SECRET-KEY" not in seen["url"] and "SECRET-KEY" not in seen["body"]


def test_retry_on_429_then_success_and_final_failure():
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(429) if n["c"] < 3 else httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})
    p = providers.OpenAIProvider("k", "m", mk(handler))
    assert p.complete("s", "p") == "ok" and n["c"] == 3
    q = providers.OpenAIProvider("SECRET-KEY", "m", mk(lambda r: httpx.Response(500)))
    with pytest.raises(ProviderError) as e:
        q.complete("s", "p")
    assert "SECRET-KEY" not in str(e.value)
    with pytest.raises(ProviderError):
        providers.OpenAIProvider("k", "m", mk(lambda r: httpx.Response(401))).complete("s", "p")
    with pytest.raises(ProviderError):
        providers.OpenAIProvider("k", "m", mk(lambda r: httpx.Response(200, json={"weird": 1}))).complete("s", "p")


def test_timeout_is_reported_not_raised_raw():
    def handler(req):
        raise httpx.ReadTimeout("slow")
    with pytest.raises(ProviderError):
        providers.GeminiProvider("k", "m", mk(handler)).complete("s", "p")


class FakeProvider(providers.Provider):
    name, model = "fake", "fake-1"

    def __init__(self, reply):
        super().__init__(None)
        self.reply, self.calls = reply, 0

    def complete(self, system, prompt, json_mode=False):
        self.calls += 1
        return self.reply(prompt) if callable(self.reply) else self.reply


def live_service(reply):
    s = LLMService(FakeProvider(reply))
    s.forced_offline = False
    return s


def test_service_cache_and_status(monkeypatch):
    s = live_service("answer")
    assert s.live and s.status()["mode"] == "live" and "LIVE AI" in s.status()["label"]
    assert s.complete("a", "b") == "answer" and s.complete("a", "b") == "answer"
    assert s.provider.calls == 1                       # second call served from cache
    s.forced_offline = True
    assert s.status()["mode"] == "offline"
    with pytest.raises(ProviderError):
        s.complete("a", "b")


def test_complete_json_validates_schema():
    class M(BaseModel):
        x: int
    assert live_service('{"x": 3}').complete_json("s", "p", M).x == 3
    assert live_service('```json\n{"x": 4}\n```').complete_json("s", "p", M).x == 4
    with pytest.raises(ProviderError):
        live_service('{"x": "nope"}').complete_json("s", "p", M)
    with pytest.raises(ProviderError):
        live_service("not json").complete_json("s", "p", M)


HITS = [{"id": f"c{i}", "doc_id": "d", "doc_name": "N.pdf", "page": i, "heading": None, "snippet": f"s{i}", "score": 0.5,
         "source": "user", "topic_id": "tcp", "text": f"chunk {i} text"} for i in (1, 2, 3)]


def test_live_grounded_drops_invented_citations(monkeypatch):
    monkeypatch.setattr(tutor, "llm", live_service("TCP uses SYN [1] and ACK [3] and a made up fact [9]."))
    text, cites, chk = tutor.live_grounded("q", HITS)
    assert chk["valid"] == [1, 3] and chk["dropped"] == [9]
    assert [c["n"] for c in cites] == [1, 2] and [c["page"] for c in cites] == [1, 3]
    assert "[9]" not in text and "[2]" in text   # remapped: old [3] became [2]


def test_live_grounded_without_valid_citation_falls_back(monkeypatch):
    monkeypatch.setattr(tutor, "llm", live_service("Unsupported claim [7]."))
    assert tutor.live_grounded("q", HITS) is None
    monkeypatch.setattr(tutor, "llm", live_service("NOT_IN_MATERIAL"))
    assert tutor.live_grounded("q", HITS)[0] == "NOT_IN_MATERIAL"


def test_live_grounded_provider_failure_returns_none(monkeypatch):
    def boom(prompt):
        raise ProviderError("down")
    monkeypatch.setattr(tutor, "llm", live_service(boom))
    assert tutor.live_grounded("q", HITS) is None


def test_live_written_grading_validated_with_fallback(monkeypatch):
    q = next(x for x in exam.all_questions("cn") if x["type"] == "short" and x["topic_id"] == "dhcp")
    monkeypatch.setattr(exam, "llm", live_service('{"score": 0.8, "feedback": "Good.", "missed": []}'))
    g = exam.grade_written(q, "client discover offer request acknowledge lease broadcast")
    assert g["score"] == 0.8 and "live LLM" in g["grader"]
    monkeypatch.setattr(exam, "llm", live_service('{"score": 7}'))
    g = exam.grade_written(q, "client discover offer request acknowledge lease broadcast")
    assert "fell back to offline" in g["grader"] and g["score"] == 1.0


def test_live_question_generation_schema(monkeypatch):
    good = json.dumps({"questions": [
        {"type": "mcq", "difficulty": "easy", "question": "Which port does DNS use by default?", "options": ["21", "53", "80"], "answer": 1, "explanation": "UDP port 53."},
        {"type": "mcq", "difficulty": "easy", "question": "Broken question with bad answer index?", "options": ["a", "b", "c"], "answer": 9, "explanation": "bad index"},
        {"type": "short", "difficulty": "medium", "question": "Explain DNS caching and TTL.", "explanation": "Caches reduce load.", "rubric": ["cache", "ttl"]}]})
    monkeypatch.setattr(exam, "llm", live_service(good))
    out = exam.generate_live("cn", "dns", 3)
    assert len(out) == 2                                  # invalid-index MCQ was discarded
    monkeypatch.setattr(exam, "llm", live_service("garbage"))
    with pytest.raises(ProviderError):
        exam.generate_live("cn", "dns", 3)


def test_api_reports_offline_when_generation_requested(client):
    r = client.post("/api/questions/generate", json={"topic_id": "dns"})
    assert r.status_code == 503 and "live" in r.json()["detail"].lower()
