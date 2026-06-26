# slack-ai-teammate

Slack에서 `@봇`을 호출하면 팀원처럼 응답하는 멀티플레이어 AI 에이전트.
**웹 위저드**에서 토큰을 입력·검증하면 봇이 라이브로 기동됩니다.
두뇌 = 아무 **OpenAI 호환 LLM 엔드포인트**(vLLM/Ollama/사설 게이트웨이 등), 도구 = GitHub 읽기 전용.

> 로컬 단일 머신 전용. Socket Mode(공인 URL 불필요) + 읽기 전용 도구.

## 구조

```
frontend/  Next.js 위저드 (ui-kit 디자인시스템)
   │  fetch
backend/   FastAPI — 검증 API + 봇 lifecycle
   │  subprocess (env 주입)
worker/    Slack Socket Mode 봇 (LLM function-calling)
```

- **frontend** — 6스텝 위저드: Slack앱 생성 → 토큰 → LLM 엔드포인트 → GitHub → 페르소나 → 리뷰·생성. 스텝별 검증 게이트.
- **backend** — `verify/*`(토큰 검증, 타임아웃·마스킹) · `/bot`(생성=Fernet 저장+spawn) · 상태 폴링 · 중지/재기동. 단일 봇 슬롯, 상태머신(stopped/spawning/running/crashed).
- **worker** — 스레드 전체를 맥락으로 쓰는 멀티플레이어 봇. `gh` CLI로 코드·이슈 조회. 응답에 cost 표기.

봇 config는 Fernet 암호화 저장(키 분리, 레포 밖 `~/.claude-tag-poc/`). 토큰은 API 응답·로그에 노출되지 않습니다.

## 실행

전제: `uv`, `pnpm`, `gh` CLI 설치. 로컬 전용(127.0.0.1).

```bash
# 1) 백엔드
uv sync --extra test
./run-backend.sh                 # 127.0.0.1:8000

# 2) 프론트엔드 (별도 터미널)
cd frontend && pnpm install && pnpm dev   # localhost:3000
```

브라우저에서 `localhost:3000` → 위저드를 따라 진행.

### 위저드가 받는 값

| 스텝 | 값 | 발급 위치 |
|---|---|---|
| Slack 토큰 | `xapp-…` | Basic Information → App-Level Tokens (`connections:write`) |
| | `xoxb-…` | Install App → Install to Workspace |
| LLM | base URL · API key · model id | OpenAI 호환 엔드포인트 |
| GitHub | org · PAT | read-only fine-grained PAT 권장 |
| 페르소나 | 시스템 프롬프트 (선택) | 비우면 기본값 |

Slack 앱 자체는 위저드 스텝0의 manifest를 [api.slack.com/apps](https://api.slack.com/apps)에 붙여넣어 1회 생성합니다(프로그래매틱 생성 불가 — config token이 수동 발급이라 의도적으로 가이드 처리).

"봇 생성"을 누르면 config가 저장되고 워커가 기동됩니다. 채널에서 `/invite @봇` 후 멘션하세요.

## 개발

```bash
uv run pytest             # 백엔드 19 tests
cd frontend && pnpm exec tsc --noEmit
```

## 로드맵

- [x] 웹 위저드 봇 생성 + lifecycle (생성/중지/재기동/상태)
- [ ] tool registry (builtin/RAG/MCP 통합 확장점)
- [ ] 문서 RAG 도구 (임베딩 + 벡터스토어)
- [ ] MCP 연동 (외부 도구)
- [ ] 채널별 도구 화이트리스트 + 비용/rate 한도
- [ ] 스트리밍 응답 · 감사 로그 영속화

## 한계

- 로컬 단일 머신·단일 봇 슬롯 전용.
- 도구 = 읽기 전용(의도적). 모델 품질에 비례.
- 워커 프로세스 종료 시 봇 중단 — 상태 표시 + 수동 재기동 제공.

## 라이선스

MIT
