"""GLM-5.2 에이전트 루프 — OpenAI 호환 API + function calling."""

import json
import os

from openai import OpenAI

from .config import LLM_API_KEY, LLM_BASE_URL, MODEL
from .registry import ToolRegistry
from .tools import register_builtins

registry = ToolRegistry()
register_builtins(registry)

# 타임아웃 — reasoning 모델 지연·엔드포인트 행 시 워커 블로킹 방지
LLM_TIMEOUT = 120.0
client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL, timeout=LLM_TIMEOUT)

DEFAULT_SYSTEM_PROMPT = (
    "너는 Slack 채널의 팀원처럼 동작하는 AI 어시스턴트다. "
    "연결된 GitHub org의 코드·이슈를 도구로 조회해 사실 기반으로 답한다. "
    "추측하지 말고, 모르면 도구로 확인하거나 모른다고 말한다. "
    "답변은 간결한 한국어. 코드·식별자는 원형 보존."
)
# 위저드 페르소나 주입(env) — 없으면 기본값
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT", "").strip() or DEFAULT_SYSTEM_PROMPT

MAX_ITERS = 8  # 도구 호출 무한루프 방지


def run_agent(conversation):
    """conversation: [{role, content}, ...] (system 제외). 반환: (답변텍스트, 누적비용USD)."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *conversation]
    total_cost = 0.0
    tool_schemas = registry.schemas()  # 요청 시점 빌드

    for _ in range(MAX_ITERS):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tool_schemas,
            tool_choice="auto",
        )
        usage = getattr(resp, "usage", None)
        if usage is not None:
            total_cost += getattr(usage, "cost", 0.0) or 0.0

        msg = resp.choices[0].message

        # 어시스턴트 메시지 재구성 (reasoning_content 등 비표준 필드 제외)
        assistant_msg = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            assistant_msg["tool_calls"] = [
                {
                    "id": c.id,
                    "type": "function",
                    "function": {"name": c.function.name, "arguments": c.function.arguments},
                }
                for c in msg.tool_calls
            ]
        messages.append(assistant_msg)

        if not msg.tool_calls:
            return (msg.content or ""), total_cost

        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = registry.dispatch(call.function.name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result,
            })

    return "최대 반복 횟수 도달. 작업 종료.", total_cost
