"""도구 레지스트리 — builtin/RAG/MCP 통합 확장점.

스키마와 실행 함수를 한 곳에 등록해 이중 동기화(TOOL_SCHEMAS + dict + dispatch)를 제거.
agent는 요청 시점에 schemas()를 빌드한다(런타임 도구 변동 대비 — 추후 MCP 도구가
끊겨도 stale 스냅샷이 안 생기도록).
"""

from collections.abc import Callable
from typing import Any


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, dict[str, Any]] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        fn: Callable[..., Any],
    ) -> None:
        self._tools[name] = {
            "schema": {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                },
            },
            "fn": fn,
        }

    def schemas(self) -> list[dict[str, Any]]:
        """OpenAI tool schema 목록 — 요청 시점 호출."""
        return [t["schema"] for t in self._tools.values()]

    def dispatch(self, name: str, args: dict[str, Any]) -> str:
        entry = self._tools.get(name)
        if not entry:
            return f"[unknown tool: {name}]"
        try:
            return str(entry["fn"](**args))
        except Exception as e:  # noqa: BLE001 — 인자 오류 등 모델에 피드백
            return f"[tool error] {e}"

    def names(self) -> list[str]:
        return list(self._tools)
