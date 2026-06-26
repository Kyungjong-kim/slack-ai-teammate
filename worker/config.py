import os

from dotenv import load_dotenv

load_dotenv()

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
SLACK_APP_TOKEN = os.environ["SLACK_APP_TOKEN"]

# 아무 OpenAI 호환 LLM 엔드포인트나 연결 가능 (vLLM/Ollama/사설 게이트웨이 등)
LLM_API_KEY = os.environ["LLM_API_KEY"]
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://your-llm-endpoint/v1")
MODEL = os.getenv("MODEL", "your-model-id")
