import pytest
from fastapi.testclient import TestClient
from slack_sdk.errors import SlackApiError

from backend import verify
from backend.main import app

client = TestClient(app)

VALID = {"bot_token": "xoxb-abc", "app_token": "xapp-abc"}


class _FakeClient:
    def __init__(self, resp=None, exc=None):
        self._resp = resp
        self._exc = exc

    def auth_test(self):
        if self._exc:
            raise self._exc
        return self._resp


def test_invalid_app_token_format():
    r = client.post("/verify/slack", json={"bot_token": "xoxb-x", "app_token": "nope"})
    assert r.json() == {"ok": False, "detail": None, "error": "App-Level Token 형식 오류 (xapp- 로 시작)"}


def test_invalid_bot_token_format():
    r = client.post("/verify/slack", json={"bot_token": "nope", "app_token": "xapp-x"})
    assert r.json()["ok"] is False
    assert "Bot Token" in r.json()["error"]


def test_success(monkeypatch):
    monkeypatch.setattr(
        verify, "_slack_client",
        lambda token: _FakeClient(resp={"team": "MyTeam", "user": "mybot"}),
    )
    r = client.post("/verify/slack", json=VALID)
    body = r.json()
    assert body["ok"] is True
    assert body["detail"] == "MyTeam / @mybot"


def test_auth_error_masked(monkeypatch):
    err = SlackApiError("invalid", {"error": "invalid_auth"})
    monkeypatch.setattr(verify, "_slack_client", lambda token: _FakeClient(exc=err))
    r = client.post("/verify/slack", json=VALID)
    body = r.json()
    assert body["ok"] is False
    assert body["error"] == "Slack 인증 실패: invalid_auth"
    # 토큰 미노출 확인
    assert "xoxb" not in r.text


def test_connection_failure(monkeypatch):
    monkeypatch.setattr(
        verify, "_slack_client",
        lambda token: _FakeClient(exc=RuntimeError("boom")),
    )
    r = client.post("/verify/slack", json=VALID)
    assert r.json()["ok"] is False
    assert "연결 실패" in r.json()["error"]
    assert "boom" not in r.text  # 원문 미노출
