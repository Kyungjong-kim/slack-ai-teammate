#!/usr/bin/env bash
# 백엔드 dev 서버 — 로컬 전용(127.0.0.1)
exec uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
