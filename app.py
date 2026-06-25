"""Slack 봇 진입점 — Socket Mode (공인 URL·서버 불필요)."""

import logging
import re

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from agent import run_agent
from config import SLACK_APP_TOKEN, SLACK_BOT_TOKEN

logging.basicConfig(level=logging.INFO)

app = App(token=SLACK_BOT_TOKEN)
BOT_USER_ID = app.client.auth_test()["user_id"]
_seen = set()  # 재시도 중복 처리 방지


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
    if cmid and cmid in _seen:
        return
    if cmid:
        _seen.add(cmid)

    channel = event["channel"]
    thread_ts = event.get("thread_ts", event["ts"])

    messages = build_messages(channel, thread_ts)
    placeholder = client.chat_postMessage(channel=channel, thread_ts=thread_ts, text="🧠 생각 중…")
    try:
        reply, cost = run_agent(messages)
        text = f"{reply}\n\n_cost ≈ ${cost:.4f}_" if cost else reply
    except Exception as e:  # noqa: BLE001 — 데모 안정성
        logger.exception("agent failed")
        text = f"⚠️ 오류: {e}"
    client.chat_update(channel=channel, ts=placeholder["ts"], text=text)


if __name__ == "__main__":
    SocketModeHandler(app, SLACK_APP_TOKEN).start()
