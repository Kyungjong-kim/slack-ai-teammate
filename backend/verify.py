"""위저드 검증 API — 외부 의존 검증 게이트.

원칙: 타임아웃 필수, 토큰은 응답·에러에 echo 금지(Slack 에러 코드만 노출).
"""

import os
import subprocess

from fastapi import APIRouter
from openai import OpenAI
from pydantic import BaseModel
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

router = APIRouter(prefix="/verify", tags=["verify"])

VERIFY_TIMEOUT = 10  # 초 — 엔드포인트 행 방지


class VerifyResult(BaseModel):
    ok: bool
    detail: str | None = None  # 성공 요약(팀·봇명 등 — 토큰 아님)
    error: str | None = None  # 실패 사유(마스킹된 코드만)


class SlackVerifyReq(BaseModel):
    bot_token: str
    app_token: str


def _slack_client(token: str) -> WebClient:
    """테스트에서 monkeypatch 가능하도록 분리."""
    return WebClient(token=token, timeout=VERIFY_TIMEOUT)


@router.post("/slack", response_model=VerifyResult)
def verify_slack(req: SlackVerifyReq) -> VerifyResult:
    if not req.app_token.startswith("xapp-"):
        return VerifyResult(ok=False, error="App-Level Token 형식 오류 (xapp- 로 시작)")
    if not req.bot_token.startswith("xoxb-"):
        return VerifyResult(ok=False, error="Bot Token 형식 오류 (xoxb- 로 시작)")
    try:
        resp = _slack_client(req.bot_token).auth_test()
    except SlackApiError as e:
        code = (e.response or {}).get("error", "auth_failed")
        return VerifyResult(ok=False, error=f"Slack 인증 실패: {code}")
    except Exception:
        return VerifyResult(ok=False, error="Slack 연결 실패 (네트워크/타임아웃)")
    return VerifyResult(ok=True, detail=f"{resp['team']} / @{resp['user']}")


# ── LLM 엔드포인트 ──────────────────────────────────────────────────────────


class LlmVerifyReq(BaseModel):
    base_url: str
    api_key: str
    model: str


def _openai_client(base_url: str, api_key: str) -> OpenAI:
    """테스트에서 monkeypatch 가능하도록 분리."""
    return OpenAI(base_url=base_url, api_key=api_key, timeout=VERIFY_TIMEOUT)


@router.post("/llm", response_model=VerifyResult)
def verify_llm(req: LlmVerifyReq) -> VerifyResult:
    if not req.base_url.strip() or not req.model.strip():
        return VerifyResult(ok=False, error="엔드포인트 URL과 모델 ID 필요")
    try:
        client = _openai_client(req.base_url, req.api_key)
        # 경량 ping — max_tokens=1 (비용·지연 최소)
        client.chat.completions.create(
            model=req.model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=1,
        )
    except Exception as e:  # noqa: BLE001 — 원문 대신 분류된 메시지만 노출
        return VerifyResult(ok=False, error=f"LLM 검증 실패: {_classify_llm_error(e)}")
    return VerifyResult(ok=True, detail=f"모델 {req.model} 응답 OK")


def _classify_llm_error(e: Exception) -> str:
    """예외 타입만으로 분류 — base_url/key 원문 노출 방지."""
    name = type(e).__name__
    if "Authentication" in name:
        return "인증 실패 (API key 확인)"
    if "NotFound" in name:
        return "모델/엔드포인트 없음"
    if "Connection" in name or "Timeout" in name:
        return "연결 실패 (URL/네트워크 확인)"
    return "엔드포인트 응답 오류"


# ── GitHub ─────────────────────────────────────────────────────────────────


class GithubVerifyReq(BaseModel):
    org: str
    token: str


def _gh_whoami(token: str) -> subprocess.CompletedProcess:
    """gh api user 로 토큰 유효성 확인. GH_TOKEN env 주입(머신 gh 세션보다 우선)."""
    env = {**os.environ, "GH_TOKEN": token}
    return subprocess.run(
        ["gh", "api", "user", "-q", ".login"],
        capture_output=True,
        text=True,
        timeout=VERIFY_TIMEOUT,
        env=env,
    )


@router.post("/github", response_model=VerifyResult)
def verify_github(req: GithubVerifyReq) -> VerifyResult:
    if not req.token.strip() or not req.org.strip():
        return VerifyResult(ok=False, error="GitHub org와 토큰 필요")
    try:
        p = _gh_whoami(req.token)
    except FileNotFoundError:
        return VerifyResult(ok=False, error="gh CLI 미설치 (brew install gh)")
    except subprocess.TimeoutExpired:
        return VerifyResult(ok=False, error="GitHub 연결 타임아웃")
    if p.returncode != 0:
        return VerifyResult(ok=False, error="GitHub 인증 실패 (토큰 확인)")
    return VerifyResult(ok=True, detail=f"@{p.stdout.strip()} / org: {req.org}")
