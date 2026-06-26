"""읽기 전용 도구 — GitHub(`gh` CLI) 경유. 사이드이펙트 없음."""

import os
import subprocess

MAX_OUTPUT = 4000  # 컨텍스트 폭주 방지
# 검색 대상 GitHub org — gh `--owner` 필터로 주입 (인라인 org: 는 코드내용으로 오인됨)
OWNER = os.getenv("GITHUB_ORG", "your-org")


def _run(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "[timeout]"
    except FileNotFoundError:
        return "[gh CLI 미설치 — `brew install gh && gh auth login`]"
    if p.returncode != 0:
        return f"[gh error] {(p.stderr or '').strip() or 'unknown'}"
    out = (p.stdout or "").strip() or "(빈 결과)"
    return out[:MAX_OUTPUT]


def github_search_code(query, limit=5):
    return _run(["gh", "search", "code", query, "--owner", OWNER, "--limit", str(limit)])


def github_search_issues(query, limit=5):
    return _run([
        "gh", "search", "issues", query, "--owner", OWNER, "--limit", str(limit),
        "--json", "number,title,repository,state,url",
    ])


def github_view_issue(repo, number):
    return _run(["gh", "issue", "view", str(number), "--repo", repo, "--comments"])


TOOLS = {
    "github_search_code": github_search_code,
    "github_search_issues": github_search_issues,
    "github_view_issue": github_view_issue,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "github_search_code",
            "description": "지정한 GitHub org 전체에서 코드 검색. 순수 키워드만 넣어라(org: 접두사 불필요).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "검색 키워드. 예: 'useAuth', '토큰 만료'"},
                    "limit": {"type": "integer", "description": "최대 결과 수", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "github_search_issues",
            "description": "지정한 GitHub org 전체에서 이슈/PR 검색. 순수 키워드만 넣어라(org: 접두사 불필요).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "검색 키워드. 예: '로그인 버그', 'is:issue is:open 채팅'"},
                    "limit": {"type": "integer", "description": "최대 결과 수", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "github_view_issue",
            "description": "특정 이슈 본문 + 코멘트 조회.",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "owner/repo. 예: 'your-org/your-repo'"},
                    "number": {"type": "integer", "description": "이슈 번호"},
                },
                "required": ["repo", "number"],
            },
        },
    },
]


def dispatch_tool(name, args):
    fn = TOOLS.get(name)
    if not fn:
        return f"[unknown tool: {name}]"
    try:
        return str(fn(**args))
    except Exception as e:  # 도구 호출 인자 오류 등 — 모델에 피드백
        return f"[tool error] {e}"
