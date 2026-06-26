# claude-tag-poc 제품화 플랜 — 웹 위저드 기반 Slack 에이전트 서비스

> 작성 2026-06-26. SoT(Single Source of Truth) — 재진입 시 이 문서 먼저 로드.
> 메인 계획 + architecture 서브에이전트 2회 비판 검증을 거쳐 합의된 로드맵.

---

## 1. 목표 비전

웹 화면 위저드에서 사용자가 스텝별로 값을 입력 → 각 스텝 조건(검증) 충족 시 다음 진행 → 마지막 "생성" 클릭 시 **Slack봇이 라이브 상태로 기동**되는 플로우.

최종 지향: gh 정적 도구를 넘어 **문서 임베딩(RAG) + 동적 툴 + MCP 연동**을 갖춘 Slack 에이전트 서비스.

### 비전 재정의 (중요 — 환상 제거)

"생성 = Slack봇 생성 완료"는 두 작업의 혼합:
- (A) Slack **앱** 자체 생성 — 토큰·스코프·소켓모드 구성
- (B) 그 앱을 구동하는 **워커 프로세스** 기동

**(A)는 자동화 불가.** `apps.manifest.create` API가 있어도 configuration token을 워크스페이스 소유자가 api.slack.com에서 수동 발급해야 함(12h refresh). 수동을 못 없애면서 작업량만 폭증 → **경로 A 폐기.**

→ 위저드의 진짜 가치 = ① 토큰 검증으로 삽질 제거 ② 워커 기동 자동화 ③ 라이브 상태 가시화. **앱 자체 생성은 "스텝0: Slack 앱 만들기"로 명시**하고 manifest 복사버튼 + api.slack.com 딥링크 + 토큰 위치 가이드로 손잡아줌(숨기지 않음).

---

## 2. 확정 결정사항

| 항목 | 결정 | 근거 |
|---|---|---|
| 봇 관리 범위 | **단일 봇 슬롯** (재설정=교체) | dict·목록뷰 불필요, MVP 최소 |
| 동시성 모델 | **봇당 1 subprocess** | 기존 app.py 재사용(env 주입), 장애 폭발반경 최소, 전역상태 리팩터 회피 |
| 프론트엔드 | **Next.js / React** (API-first 분리) | 서비스 지향 폴리시드 UI |
| UI 컴포넌트 | **ui-kit 디자인시스템 필수** (`~/projects/ui-kit`, git dependency) | 개인 프로젝트 UI=ui-kit 기반 규칙. raw·타 라이브러리 금지 |
| 백엔드 | **FastAPI** | verify API·워커 관리 |
| config 저장 | **bot.json + Fernet 암호화** | LLM key·gh PAT 디스크 평문 회피 (cryptography 1의존성) |
| Slack 앱 생성 | **경로 A 폐기**, 수동 가이드 | config token 수동 불가피 |
| capability 순서 | **registry → RAG → MCP** | 난이도·차단리스크 오름차순 |

---

## 3. 아키텍처

```
[Next.js 위저드] ──fetch (스텝별 검증)──▶ [FastAPI]
  스텝0 Slack앱 생성 가이드(manifest 복사+딥링크)   ├ POST /verify/slack   auth.test
  스텝1 토큰 2종(xapp/xoxb) ──────────▶            ├ POST /verify/llm     max_tokens=1 ping
  스텝2 LLM 엔드포인트 ────────────────▶            ├ POST /verify/github  gh api user (GH_TOKEN 주입)
  스텝3 GitHub org ───────────────────▶            ├ POST /bot   교체 spawn (기존 stop→새 start)
  스텝4 페르소나(선택)                               ├ GET  /bot   상태(run/dead)
  스텝5 리뷰→생성 ────────────────────▶            └ POST /bot/stop|restart
                                                         │ env 주입
                                            [bot.json — Fernet 암호화]
                                                         ▼
                                    [워커 = 기존 app.py subprocess 1개]
                                                         │
                                            [tool registry] ──┬─ builtin (gh 토글)
                                                              ├─ RAG (search_docs)
                                                              └─ MCP (mcp__<svr>__<tool>)
```

---

## 4. Phase 로드맵

### Phase -1 — 엔지니어링 베이스라인 (Phase 0 선결, 건너뜀 금지)

Phase 0의 "subprocess 봇 기동" 게이트의 암묵 전제. 안 정하면 Phase 0에서 즉시 막힘.

- **레포 구조 3분할**: `worker/`(기존 4파일 이관·패키지화) · `backend/`(FastAPI) · `frontend/`(Next.js). worker 패키지화해야 subprocess 안정 임포트.
- **python 매니저**: venv+pip → **uv + pyproject.toml** 전환(프로젝트 표준). subprocess가 쓸 인터프리터 경로 고정.
- **node 매니저·스크립트**: pnpm. dev 동시 기동(backend+frontend) 스크립트 정의.
- **실행모델 선언**: **로컬 단일 머신 전용 / FastAPI 127.0.0.1 바인딩** 1순위 전제 명문화 (보안 범위의 근간).
- **pytest 하네스 부트스트랩**: 빈 `tests/` + conftest 1개. 이후 모든 Phase 게이트에 pytest 결합.
- **Fernet 키 위치 결정**: bot.json과 다른 경로(OS keychain or 별도 secret 파일). 같은 디스크 평문 키면 암호화 무의미.
- **공개자산 마스킹 게이트**: 개인 MIT 공개 레포 → 커밋 전 사내 식별자·LLM 엔드포인트·org 기본값 grep 0건 검증 (feedback_public_asset_masking).
- **게이트**: 3분할 구조에서 `uv run` 워커 기동 + `pnpm dev` 프론트 기동 + `pytest` 빈 통과.

### 골격 (봇 기동)

#### Phase 0 — 워커 env화 + PoC 부채 정리 (타당성 게이트)
- `config.py`·`tools.py`의 모듈레벨 env 의존을 subprocess env 주입으로 전환
- `tools.py`에 `GH_TOKEN` env 주입 추가
- **GH 인증 통일 결정**: 위저드 PAT를 `GH_TOKEN`으로 주입 → gh CLI가 이를 우선 사용. 로컬 `gh auth login` 세션 의존 폐기(명시적 전환). 두 경로 충돌 제거.
- **PoC 부채 정리** (상시 가동 제품화 → 데모와 다름):
  - `app.py` `_seen` set 무한증가 → `collections.deque(maxlen=N)` or TTL 교체 (메모리 누수 차단)
  - `app.py` 예외 원문 노출(`⚠️ 오류: {e}`) → sanitize (토큰·내부경로 유출 방지)
  - `agent.py` LLM 호출 타임아웃 추가
- 스트리밍은 **명시적 비채택**(PoC 범위 외 — placeholder 유지). 추후 별도 결정.
- **게이트**: subprocess로 토큰 주입해 봇 기동 성공 + 부채 정리 단위테스트 통과. 막히면 전체 재설계.

#### Phase 1 — verify API 4종
- `POST /verify/slack` → `auth.test`
- `POST /verify/llm` → `max_tokens=1` 경량 ping (풀 호출·비용 회피)
- `POST /verify/github` → `gh api user` (GH_TOKEN 주입, 무거운 search 회피)
- 각 검증 **명시적 타임아웃 10s + 재검증 버튼**(자동 백오프 과함)
- **응답·로그 토큰 마스킹** 적용 (verify 응답에 토큰 echo 금지)
- **게이트**: pytest(성공/타임아웃/잘못된 토큰/5xx 분기, httpx mock) + curl 4종 통과.

#### Phase 2 — 단일봇 lifecycle
- `Popen` 1슬롯: spawn / stop / restart
- **상태머신 정식화**: `spawning`(Popen 직후~소켓 connected 전) → `running` → `unhealthy`(소켓 끊김) / `crashed`(spawn됐다 죽음) / `stopped` / `verify_failed`. run/dead 2상태 금지(위저드 "라이브 가시화" 거짓 방지)
- **FastAPI 부팅 복구**: 재기동 시 bot.json의 last bot 자동 spawn 여부 결정·구현
- **워커 crash 자동 재기동**: 소켓 끊김·LLM 5xx로 死 시 재기동 정책 (무한루프 방지 백오프)
- `GET /health` 헬스체크 + 워커 liveness ≠ Slack 소켓 connected 구분
- bot.json Fernet 암호화 저장·로드
- subprocess stdout **ring buffer**로 캡처 (무제한 금지 — 로그 폭주 전례)
- **비용/rate 가드**: per-channel 분당 N회 + 일일 cost cap, 초과 시 거절 메시지 (LLM 비용 폭주 방어)
- **게이트**: pytest(상태전이) + 띄우고/끄고/상태 폴링 + 한도 초과 거절 동작.

#### Phase 3 — Next.js 위저드 UI (ui-kit 기반)
- **UI는 ui-kit 디자인시스템 컴포넌트로만 구현** (raw·타 라이브러리 금지). 연동 = git dependency `github:Kyungjong-kim/ui-kit` (반복 잦으면 `file:` 전환). ui-kit에 없는 컴포넌트는 ui-kit에 먼저 추가 검토.
- 컴포넌트 매핑: 스텝 네비 `stepper` / 스텝 컨테이너 `card` / 입력 `input`·`textarea` / 검증·생성 `button` / 성공·실패 `toast` / 봇 교체 확인 `alert-dialog` / 모델 선택 `select`·`combobox`
- 스텝0(Slack 앱 가이드) ~ 스텝5(리뷰→생성), 스텝별 검증 게이트 연결
- 생성 = 교체 spawn → 라이브 상태 폴링
- **게이트**: 웹에서 생성 → 슬랙 라이브 확인.

> capability 확장 위저드 스텝의 ui-kit 매핑: builtin 토글 `switch`(Phase 4) / 문서 업로드 `file-upload`·`progress`(Phase 5) / MCP 노출 도구 미리보기 `tag`·`badge`(Phase 6).

### capability 확장 (registry → RAG → MCP)

#### Phase 4 — tool registry 리팩터 (UI 무관, 선행)
- `TOOL_SCHEMAS` + `TOOLS` dict + `dispatch_tool` 3중 수기 동기화 → `registry.schemas()` / `registry.dispatch()` 단일 인터페이스
- builtin gh 3종을 registry로 이관
- `agent.py`의 `tools=TOOL_SCHEMAS` 전역 참조 → **요청 시점 `registry.schemas()` 빌드**(MCP stale 방지)
- 모든 후속 capability가 이 인터페이스로 꽂힘. **차단리스크 0, 순수 리팩터.**
- **게이트**: pytest(`schemas()`/`dispatch()` 동등성·미등록 도구 폴백 — 순수함수, 회귀위험 큼).

#### Phase 5 — RAG capability
- **착수 전 게이트**: LLM 엔드포인트 `/embeddings` 제공 여부 확인. 없으면 `EMBED_BASE_URL`/`EMBED_MODEL` 분리, 그래도 없으면 RAG 순위 강등(또는 문서형 MCP로 우회)
- 업로드 → **고정 크기 chunk** → embed → **sqlite-vec** (파일기반·증분 upsert, 단일봇 모델 정합)
- 문서 교체 = drop & rebuild (증분 인덱싱 과투자, PoC 제외)
- **인덱스 파일 lifecycle**: sqlite-vec 파일 위치 정의 + 봇 교체 시 이전 인덱스 drop(stale 잔존 방지)
- `search_docs`를 registry에 도구 등록
- 임베딩 호출 **비용 집계** 확장 (usage 가시성)
- **게이트**: pytest(chunk 경계·upsert 정합) + curl 검증 후 위저드 "문서" 스텝(동기·소량·진행률 UI 생략, "완료/실패"만)

#### Phase 6 — MCP capability
- **transport = SSE/HTTP 우선** (워커가 이미 subprocess → stdio MCP 중첩 회피). stdio 전용 서버는 말미 선택 확장
- **전용 asyncio 루프 스레드** + `run_coroutine_threadsafe(...).result()`로 동기 워커 ↔ async MCP SDK 브리지 (매 호출 `asyncio.run()` 금지 — 세션 유지 불가)
- `list_tools` → OpenAI tool schema 변환기:
  - 중첩/oneOf/$ref 비호환 구조 → 평탄화 or 도구 제외 폴백 (무손실 가정 금지)
  - **네임스페이스 prefix** `mcp__<server>__<tool>` (이름 충돌 방지)
  - per-server **allowlist** or 상한 N (도구 20~50개 폭증 → 토큰·tool_choice 정확도 방어)
- **fault isolation**: MCP 서버 死 ≠ 워커 死. registry가 MCP 도구를 휘발성 처리, 끊기면 schema()에서 제외 + `[mcp unavailable]` 반환. builtin은 계속 동작
- **게이트**: pytest(schema 변환기 골든 픽스처 — 중첩/oneOf/$ref 평탄화·제외 폴백. 플랜 스스로 "가장 깨지기 쉽다" 명시한 로직, 테스트 필수) + curl 검증 후 위저드 "MCP" 스텝 (연결 테스트·노출 도구 미리보기, 블라인드 등록 금지)

#### Phase 7 — 통합·운영 하드닝
- MCP/RAG 결과도 `MAX_OUTPUT` 절단 게이트 통일
- `MAX_ITERS=8` 재예산 (RAG→MCP→builtin 조합 시 금방 소진)
- usage 통합 집계 (chat + 임베딩 + MCP 왕복)
- 보안: MCP **read-only allowlist** 정책 (외부 코드 실행·쓰기 도구 노출 통제)
- **채널별 도구 화이트리스트** (builtin 포함 — README 로드맵 흡수)
- **구조화 감사로그** (질문 → 도구호출 → 결과/실패/비용) — README "감사 로그 영속화" 흡수
- **연속 실패 알림** (워커 死·LLM 연속 5xx 통지)
- registry 동적 schema **빌드 로깅** (재현·디버깅)

---

## 5. 리스크 Top 5

1. **프로젝트 구조·실행모델 미정의** (Phase -1). 안 정하면 Phase 0 게이트가 어느 cwd·venv·인터프리터인지 미정으로 검증 불가. → Phase -1 선결.
2. **위저드 보안 베이스라인 0**. 토큰 4종 받는 폼에 127.0.0.1 바인딩·CORS·키 분리·마스킹·에러 sanitize 없음. → Phase -1/0 베이스라인.
3. **비용/rate 폭주**. 공개 멀티플레이어 + LLM key, 한도 0. 집계≠통제. → Phase 2 비용 가드.
4. **MCP async ↔ 동기 워커 동시성** (Phase 6 최대 난관). 브리지 오류 시 이벤트루프 재생성·세션 유지 불가. → 전용 루프 스레드.
5. **RAG 임베딩 엔드포인트 미검증** (Phase 5 게이트). `/embeddings` 유무 미확인. 없으면 RAG 막힘. → 착수 전 확인, 없으면 강등/MCP 우회.

추가: 3 capability 동시 투입 과설계 → registry부터 순차. 봇 상태 run/dead 2개 → 상태머신(거짓 라이브 방지).

---

## 6. 핵심 원칙

1. capability는 **registry 인터페이스로만** 꽂는다.
2. 위저드 UI는 **백엔드 capability가 curl 검증된 뒤** 추가 (API-first, UI 선행 금지).
3. capability **동시 투입 금지** — registry → RAG → MCP 순차.
4. 외부 의존 검증(verify)은 모두 **타임아웃 + 경량 호출 + 재검증** 게이트.
5. 모든 Phase 게이트 = **pytest 통과 + 수동 확인** (curl 단독 금지).
6. 토큰·비밀값은 **응답·로그·에러에서 항상 마스킹**.

---

## 7. DoD·이슈화·운영

- **제품 DoD**: 웹 위저드에서 토큰 입력 → 검증 통과 → 생성 → Slack에서 봇 응답(builtin+RAG 도구 동작) → 봇 stop/restart → 재부팅 후 복구. 전 경로 pytest+수동 통과.
- **마일스톤 매핑**: Phase = GitHub 마일스톤, 각 Phase 게이트 = 이슈 체크리스트. 개인 레포도 **이슈번호 없이 커밋 금지** 컨벤션 적용.
- **계정**: 개인 레포 → career-work로 GitHub 계정 전환(Kyungjong-kim), 커밋 Co-Authored-By 제외.
- **공개자산**: MIT 공개 → 커밋 전 사내 식별자 마스킹 검증(Phase -1 게이트).
- **README**: 제품화 진행 시 PoC 기준 README 갱신.

---

## 부록 — 현 PoC 구조 (출발점)

- `app.py` — Slack Socket Mode 진입점, app_mention 핸들러, 스레드 전체 맥락화(멀티플레이어), `_seen` 중복차단
- `agent.py` — OpenAI 호환 function-calling 루프, `MAX_ITERS=8`, `usage.cost` 누적
- `tools.py` — gh CLI 읽기전용 3종(코드/이슈 검색·이슈 조회), `MAX_OUTPUT=4000` 절단
- `config.py` — `.env` 로드 (Slack 토큰 2종 + LLM 엔드포인트 3종)
- `manifest.yml` — Slack 앱 1회 구성 (스코프·app_mention·Socket Mode)
