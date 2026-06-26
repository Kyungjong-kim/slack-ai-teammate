import pytest
from fastapi.testclient import TestClient

from backend import bot_manager, store
from backend.main import app

client = TestClient(app)

CFG = {
    "bot_token": "xoxb-secret",
    "app_token": "xapp-x",
    "base_url": "https://ep/v1",
    "api_key": "sk-x",
    "model": "m",
    "org": "o",
    "gh_token": "ghp-x",
    "system_prompt": "p",
}


@pytest.fixture(autouse=True)
def tmp_data(tmp_path, monkeypatch):
    monkeypatch.setenv("CTP_DATA_DIR", str(tmp_path))
    yield


def test_store_roundtrip_encrypted(tmp_path):
    store.save_bot(CFG)
    assert store.load_bot() == CFG
    enc = (tmp_path / "bot.json.enc").read_bytes()
    assert b"xoxb-secret" not in enc  # 평문 토큰 미저장
    store.clear_bot()
    assert store.load_bot() is None


def test_create_bot_saves_and_spawns(monkeypatch):
    captured = {}
    monkeypatch.setattr(bot_manager.manager, "spawn", lambda cfg: captured.update(cfg))
    monkeypatch.setattr(bot_manager.manager, "status", lambda: "running")
    r = client.post("/bot", json=CFG)
    assert r.json()["status"] == "running"
    assert captured["bot_token"] == "xoxb-secret"
    assert store.load_bot() == CFG  # 영속됨


def test_get_bot_never_returns_tokens(monkeypatch):
    monkeypatch.setattr(bot_manager.manager, "status", lambda: "running")
    store.save_bot(CFG)
    r = client.get("/bot")
    body = r.json()
    assert body["configured"] is True
    assert body["status"] == "running"
    assert "xoxb-secret" not in r.text  # 토큰 미반환


def test_restart_without_config_errors():
    r = client.post("/bot/restart")
    assert r.json()["error"] == "저장된 봇 없음"
