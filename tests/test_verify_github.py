import subprocess

from fastapi.testclient import TestClient

from backend import verify
from backend.main import app

client = TestClient(app)

VALID = {"org": "myorg", "token": "ghp-secret"}


def _cp(returncode, stdout=""):
    return subprocess.CompletedProcess(args=["gh"], returncode=returncode, stdout=stdout, stderr="")


def test_missing_fields():
    r = client.post("/verify/github", json={"org": "", "token": ""})
    assert r.json()["ok"] is False


def test_success(monkeypatch):
    monkeypatch.setattr(verify, "_gh_whoami", lambda t: _cp(0, "octocat\n"))
    r = client.post("/verify/github", json=VALID)
    body = r.json()
    assert body["ok"] is True
    assert body["detail"] == "@octocat / org: myorg"


def test_auth_failure_masked(monkeypatch):
    monkeypatch.setattr(verify, "_gh_whoami", lambda t: _cp(1, ""))
    r = client.post("/verify/github", json=VALID)
    assert r.json()["ok"] is False
    assert "인증 실패" in r.json()["error"]
    assert "ghp-secret" not in r.text  # 토큰 미노출


def test_gh_not_installed(monkeypatch):
    def _raise(_t):
        raise FileNotFoundError

    monkeypatch.setattr(verify, "_gh_whoami", _raise)
    r = client.post("/verify/github", json=VALID)
    assert "gh CLI 미설치" in r.json()["error"]


def test_timeout(monkeypatch):
    def _raise(_t):
        raise subprocess.TimeoutExpired(cmd="gh", timeout=10)

    monkeypatch.setattr(verify, "_gh_whoami", _raise)
    r = client.post("/verify/github", json=VALID)
    assert "타임아웃" in r.json()["error"]
