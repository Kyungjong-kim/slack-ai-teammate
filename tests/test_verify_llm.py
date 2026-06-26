from fastapi.testclient import TestClient

from backend import verify
from backend.main import app

client = TestClient(app)

VALID = {"base_url": "https://ep/v1", "api_key": "sk-secret", "model": "m1"}


class _FakeCompletions:
    def __init__(self, exc=None):
        self._exc = exc

    def create(self, **_kw):
        if self._exc:
            raise self._exc
        return object()


class _FakeOpenAI:
    def __init__(self, exc=None):
        self.chat = type("C", (), {"completions": _FakeCompletions(exc)})()


def test_missing_model():
    r = client.post("/verify/llm", json={"base_url": "x", "api_key": "k", "model": ""})
    assert r.json()["ok"] is False


def test_success(monkeypatch):
    monkeypatch.setattr(verify, "_openai_client", lambda b, k: _FakeOpenAI())
    r = client.post("/verify/llm", json=VALID)
    body = r.json()
    assert body["ok"] is True
    assert "m1" in body["detail"]


def test_auth_error_masked(monkeypatch):
    exc = type("AuthenticationError", (Exception,), {})("bad key sk-secret")
    monkeypatch.setattr(verify, "_openai_client", lambda b, k: _FakeOpenAI(exc))
    r = client.post("/verify/llm", json=VALID)
    body = r.json()
    assert body["ok"] is False
    assert body["error"] == "LLM 검증 실패: 인증 실패 (API key 확인)"
    assert "sk-secret" not in r.text  # key 미노출


def test_connection_error(monkeypatch):
    exc = type("APIConnectionError", (Exception,), {})("https://ep/v1 unreachable")
    monkeypatch.setattr(verify, "_openai_client", lambda b, k: _FakeOpenAI(exc))
    r = client.post("/verify/llm", json=VALID)
    assert "연결 실패" in r.json()["error"]
