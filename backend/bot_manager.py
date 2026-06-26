"""단일 봇 슬롯 lifecycle — subprocess(`python -m worker`) 1개 관리.

상태머신: stopped / spawning / running / crashed.
교체 모델: spawn 시 기존 봇 stop 후 새로 기동.
로그는 ring buffer(maxlen)로 캡처 — 무제한 금지(로그 폭주 방지).
"""

import os
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# config 키 → 워커 env 매핑
_ENV_MAP = {
    "bot_token": "SLACK_BOT_TOKEN",
    "app_token": "SLACK_APP_TOKEN",
    "api_key": "LLM_API_KEY",
    "base_url": "LLM_BASE_URL",
    "model": "MODEL",
    "org": "GITHUB_ORG",
    "gh_token": "GH_TOKEN",
    "system_prompt": "SYSTEM_PROMPT",
}


class BotManager:
    def __init__(self) -> None:
        self._proc: subprocess.Popen | None = None
        self._intentional_stop = False
        self._spawn_ts = 0.0
        self.logs: deque[str] = deque(maxlen=200)

    def status(self) -> str:
        if self._proc is None:
            return "stopped"
        code = self._proc.poll()
        if code is None:
            # 기동 직후 짧은 구간은 spawning
            return "spawning" if (time.monotonic() - self._spawn_ts) < 2.0 else "running"
        return "stopped" if self._intentional_stop else "crashed"

    def spawn(self, cfg: dict) -> None:
        self.stop()  # 교체
        env = {**os.environ}
        for k, env_key in _ENV_MAP.items():
            env[env_key] = str(cfg.get(k, ""))
        self._intentional_stop = False
        self._spawn_ts = time.monotonic()
        self.logs.clear()
        self._proc = subprocess.Popen(
            [sys.executable, "-m", "worker"],
            cwd=str(REPO_ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        threading.Thread(target=self._drain, args=(self._proc,), daemon=True).start()

    def _drain(self, proc: subprocess.Popen) -> None:
        if not proc.stdout:
            return
        for line in proc.stdout:
            self.logs.append(line.rstrip())

    def stop(self) -> None:
        proc = self._proc
        if proc and proc.poll() is None:
            self._intentional_stop = True
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        self._proc = None

    def recent_logs(self, n: int = 30) -> list[str]:
        return list(self.logs)[-n:]


manager = BotManager()
