.PHONY: setup backend frontend test clean

setup:
	uv sync --extra test
	cd frontend && pnpm install
	@echo ""
	@echo "✅ setup 완료. 'make backend' + 'make frontend'(별도 터미널) → localhost:3000"

backend:
	./run-backend.sh

frontend:
	cd frontend && pnpm dev

test:
	uv run pytest

clean:
	rm -rf .venv __pycache__ *.egg-info
