.PHONY: setup run clean

setup:
	python3 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt
	@test -f .env || cp .env.example .env
	@echo ""
	@echo "✅ setup 완료."
	@echo "   1) .env 채우기 (SLACK_BOT_TOKEN, SLACK_APP_TOKEN, LLM_API_KEY, LLM_BASE_URL, GITHUB_ORG)"
	@echo "   2) gh auth login (안 했으면)"
	@echo "   3) make run"

run:
	.venv/bin/python app.py

clean:
	rm -rf .venv __pycache__
