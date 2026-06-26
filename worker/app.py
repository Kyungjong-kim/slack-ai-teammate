"""Slack 봇 진입점 — Socket Mode (공인 URL·서버 불필요)."""

import logging
import re
from collections import deque

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from .agent import run_agent
from .config import SLACK_APP_TOKEN, SLACK_BOT_TOKEN

logging.basicConfig(level=logging.INFO)

app = App(token=SLACK_BOT_TOKEN)
BOT_USER_ID = app.client.auth_test()["user_id"]

# 재시도 중복 처리 방지 — 상시 가동 워커에서 무한증가 누수 방지 위해 bounded(LRU)
_SEEN_MAX = 2000
_seen = deque(maxlen=_SEEN_MAX)
_seen_set = set()


def _mark_seen(cmid):
    """이미 처리한 client_msg_id면 True, 아니면 기록 후 False."""
    if cmid in _seen_set:
        return True
    if len(_seen) == _SEEN_MAX:
        _seen_set.discard(_seen[0])  # 가장 오래된 항목이 append로 밀려남
    _seen.append(cmid)
    _seen_set.add(cmid)
    return False


def strip_mention(text):
    return re.sub(r"<@[^>]+>", "", text or "").strip()


def build_messages(channel, thread_ts):
    """스레드 전체를 대화 맥락으로 — 멀티플레이어(누구 메시지든 컨텍스트)."""
    resp = app.client.conversations_replies(channel=channel, ts=thread_ts, limit=50)
    messages = []
    for m in resp["messages"]:
        content = strip_mention(m.get("text", ""))
        if not content:
            continue
        role = "assistant" if m.get("user") == BOT_USER_ID else "user"
        messages.append({"role": role, "content": content})
    return messages


@app.event("app_mention")
def on_mention(event, client, logger):
    cmid = event.get("client_msg_id")
    if cmid and _mark_seen(cmid):
        return

    channel = event["channel"]
    thread_ts = event.get("thread_ts", event["ts"])

    messages = build_messages(channel, thread_ts)
    placeholder = client.chat_postMessage(channel=channel, thread_ts=thread_ts, text="🧠 생각 중…")
    try:
        reply, cost = run_agent(messages)
        text = f"{reply}\n\n_cost ≈ ${cost:.4f}_" if cost else reply
    except Exception:  # noqa: BLE001 — 데모 안정성
        # 원문 노출 금지(토큰·내부경로 유출 방지). 상세는 서버 로그에만.
        logger.exception("agent failed")
        text = "⚠️ 처리 중 오류가 발생했습니다."
    client.chat_update(channel=channel, ts=placeholder["ts"], text=text)


def run():
    """워커 진입점 — Socket Mode 시작 (블로킹)."""
    SocketModeHandler(app, SLACK_APP_TOKEN).start()


if __name__ == "__main__":
    run()
