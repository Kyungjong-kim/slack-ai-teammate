"""FastAPI 백엔드 — 위저드 검증 API + 봇 lifecycle 관리.

보안 베이스라인: 로컬 단일 머신 전용. 127.0.0.1 바인딩(run.py),
CORS는 로컬 프론트만 허용. 토큰은 응답·로그에 echo 금지.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import store
from backend.bot_manager import manager
from backend.verify import router as verify_router

app = FastAPI(title="claude-tag-poc backend", version="0.1.0")

# 로컬 Next.js dev 서버만 허용 (LAN 노출 방지)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(verify_router)


@app.get("/health")
def health():
    return {"status": "ok"}


# ── 봇 lifecycle ─────────────────────────────────────────────────────────────


class BotConfig(BaseModel):
    bot_token: str
    app_token: str
    base_url: str
    api_key: str
    model: str
    org: str
    gh_token: str
    system_prompt: str = ""


@app.post("/bot")
def create_bot(cfg: BotConfig):
    """생성 = config 저장(Fernet) + 워커 교체 spawn."""
    data = cfg.model_dump()
    store.save_bot(data)
    manager.spawn(data)
    return {"status": manager.status()}


@app.get("/bot")
def get_bot():
    """상태 폴링 — 토큰은 절대 반환하지 않음(configured 여부만)."""
    return {
        "status": manager.status(),
        "configured": store.load_bot() is not None,
        "logs": manager.recent_logs(),
    }


@app.post("/bot/stop")
def stop_bot():
    manager.stop()
    return {"status": manager.status()}


@app.post("/bot/restart")
def restart_bot():
    cfg = store.load_bot()
    if not cfg:
        return {"status": "stopped", "error": "저장된 봇 없음"}
    manager.spawn(cfg)
    return {"status": manager.status()}
