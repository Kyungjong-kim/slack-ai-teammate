# slack-ai-teammate

Slack에서 `@봇`을 호출하면 팀원처럼 응답하는 멀티플레이어 AI 에이전트 PoC.
두뇌 = **아무 OpenAI 호환 LLM 엔드포인트**(vLLM/Ollama/사설 게이트웨이 등), 도구 = GitHub 읽기 전용.

> 로컬 Socket Mode 실행 + 읽기 전용 도구. 외부 인프라 흔적 없이 노트북에서 동작.
> 데모는 **개인 무료 Slack 워크스페이스**에서.

## 동작 개요

```
Slack @봇 멘션 (스레드)
   → app.py (Socket Mode)
   → 스레드 전체를 대화 맥락으로 (멀티플레이어)
   → agent.py: LLM + function calling 루프
   → tools.py: gh CLI 코드/이슈 조회
   → 스레드에 응답 (cost 표기)
```

스레드 자체가 세션 — 누가 이어서 질문해도 맥락 유지.

## 원스탑 설치

### 1. 코드 셋업 (1 커맨드)

```bash
make setup          # venv + 의존성 + .env 생성
gh auth login       # 코드/이슈 도구용 (이미 했으면 생략)
```

### 2. Slack 앱 생성 — Manifest 1회 붙여넣기

클릭 설정 대신 [manifest.yml](manifest.yml) 사용:

1. https://api.slack.com/apps → **Create New App** → **From an app manifest**
2. 개인(테스트) 워크스페이스 선택
3. `manifest.yml` 내용 붙여넣기 → Create
   → 스코프·`app_mention` 이벤트·Socket Mode·봇유저 전부 자동 구성

### 3. `.env` 채우기 (수동 — 비밀값)

| 값 | 위치 | env |
|---|---|---|
| `xapp-...` | **Basic Information** → App-Level Tokens → Generate (scope `connections:write`) | `SLACK_APP_TOKEN` |
| `xoxb-...` | **Install App** → Install to Workspace → Allow | `SLACK_BOT_TOKEN` |
| LLM 키 | OpenAI 호환 엔드포인트 API 키 | `LLM_API_KEY` |
| LLM 주소 | 엔드포인트 base URL | `LLM_BASE_URL` |
| 모델 id | 서빙 모델 식별자 | `MODEL` |
| GitHub org | 검색 대상 org | `GITHUB_ORG` |

### 4. 봇 초대 + 실행

```bash
# Slack 채널에서: /invite @봇
make run
```

채널에서 `@봇 useAuth 어디서 쓰여?` 처럼 멘션.

## 데모 시나리오 (멀티플레이어)

1. A: `@봇 토큰 만료 관련 코드 어디 있어?`
2. 봇: 코드 검색 결과 응답
3. B(다른 사람): 같은 스레드에 `@봇 그 파일의 최근 이슈도 보여줘`
4. 봇: 앞 맥락 이어받아 응답 → "이어받기" 시연

## 다음 단계 (로드맵)

- [ ] 스트리밍 응답 (현재 동기 — reasoning 모델은 지연 큼)
- [ ] 문서 RAG 도구 (임베딩 + 벡터스토어)
- [ ] 채널별 도구 화이트리스트 + 토큰 한도
- [ ] 감사 로그 영속화
- [ ] 쓰기 도구(이슈 코멘트·초안 PR) + 승인 게이트
- [ ] 앰비언트(능동 보고)

## 한계 (정직하게)

- 모델 품질에 비례 — 단순~중간 작업 OK, 복잡한 코딩은 상위 모델 필요
- 도구 = 읽기 전용 (의도적 — 안전)
- 세션 = 인메모리 + Slack 스레드 (재시작 시 진행 중 상태 소실)

## 라이선스

MIT
