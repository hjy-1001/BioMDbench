import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _env(name, default=None, required=False):
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(
            f"Missing required environment variable {name}. "
            "Set it in the repository .env file or export it in the shell."
        )
    return value


def _env_int(name, default):
    raw_value = _env(name, str(default))
    try:
        return int(raw_value)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer.") from exc


def _env_optional_int(name):
    raw_value = _env(name, "")
    if raw_value in {"", "None", "none", "null"}:
        return None
    try:
        return int(raw_value)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer or empty.") from exc


SERVER_URL = _env("SERVER_URL", "https://sidereus-ai.com")
USERNAME = _env("USERNAME", required=True)
PASSWORD = _env("PASSWORD", required=True)

DEFAULT_TOOLBOX = _env("DEFAULT_TOOLBOX", "SPONGE")
DEFAULT_WORKSPACE_ID = _env_optional_int("DEFAULT_WORKSPACE_ID")
MAX_WAIT_TIME = _env_int("MAX_WAIT_TIME", 3600)
CHECK_INTERVAL = _env_int("CHECK_INTERVAL", 5)

requesty_api = _env("REQUESTY_API", _env("requesty_api", ""), required=True)
requesty_base_url = _env("REQUESTY_BASE_URL", _env("requesty_base_url", "https://router.requesty.ai/v1"))
Judge_model = _env("JUDGE_MODEL", _env("Judge_model", "openai/gpt-5.4"))

QWEN_API = _env("QWEN_API", required=True)
QWEN_BASE_URL = _env("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
QWEN_MAX_model = _env("QWEN_MAX_MODEL", _env("QWEN_MAX_model", "qwen3-max"))
