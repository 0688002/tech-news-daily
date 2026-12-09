"""运行配置：环境变量 / .env 读取。"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
IMAGE_DIR = ROOT / "images"
STATE_DIR = ROOT / ".state"


def load_dotenv(path: Path | None = None) -> None:
    """极简 .env 解析，不引入额外依赖。"""
    path = path or (ROOT / ".env")
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = _env(name, "").lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on", "y")


@dataclass
class Settings:
    # 任意 OpenAI 兼容接口
    ai_base_url: str = ""
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout: int = 180
    ai_max_tokens: int = 4096
    ai_temperature: float = 0.65
    # 封面图（OpenAI 兼容 images/generations）
    image_base_url: str = "https://apihub.agnes-ai.com/v1"
    image_api_key: str = ""
    image_model: str = "agnes-image-2.5-flash"
    image_timeout: int = 120
    # 稿件
    top_n: int = 5
    candidate_pool: int = 30
    max_age_hours: float = 48.0
    embed_images: bool = True
    images_enabled: bool = True
    image_max_bytes: int = 1_500_000
    deai_pass: bool = True
    strict_facts: bool = True
    theme_key: str = ""
    # YouTube
    youtube_enabled: bool = True
    youtube_transcript: bool = True
    youtube_transcript_limit: int = 4
    youtube_max_items: int = 14
    # 运行
    date: str = ""
    mock: bool = False
    verbose: bool = False
    account_name: str = ""

    @property
    def ai_ready(self) -> bool:
        return bool(self.ai_base_url and self.ai_api_key and self.ai_model)

    @property
    def image_ready(self) -> bool:
        return bool(self.image_base_url and (self.image_api_key or self.ai_api_key) and self.image_model)

    @property
    def missing_ai_fields(self) -> list[str]:
        missing = []
        if not self.ai_base_url:
            missing.append("AI_BASE_URL")
        if not self.ai_api_key:
            missing.append("AI_API_KEY")
        if not self.ai_model:
            missing.append("AI_MODEL")
        return missing


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        ai_base_url=_env("AI_BASE_URL").rstrip("/"),
        ai_api_key=_env("AI_API_KEY"),
        ai_model=_env("AI_MODEL"),
        ai_timeout=_env_int("AI_TIMEOUT", 180),
        ai_max_tokens=_env_int("AI_MAX_TOKENS", 4096),
        ai_temperature=_env_float("AI_TEMPERATURE", 0.65),
        image_base_url=_env("IMAGE_BASE_URL", "https://apihub.agnes-ai.com/v1"),
        image_api_key=_env("IMAGE_API_KEY") or _env("AI_API_KEY"),
        image_model=_env("IMAGE_MODEL", "agnes-image-2.5-flash"),
        image_timeout=_env_int("IMAGE_TIMEOUT", 120),
        top_n=_env_int("NEWS_TOP_N", 5),
        candidate_pool=_env_int("NEWS_CANDIDATE_POOL", 30),
        max_age_hours=_env_float("NEWS_MAX_AGE_HOURS", 48.0),
        embed_images=_env_bool("NEWS_EMBED_IMAGES", True),
        image_max_bytes=_env_int("NEWS_IMAGE_MAX_BYTES", 1_500_000),
        deai_pass=_env_bool("NEWS_DEAI_PASS", True),
        strict_facts=_env_bool("NEWS_STRICT_FACTS", True),
        theme_key=_env("NEWS_THEME"),
        youtube_enabled=_env_bool("YOUTUBE_ENABLED", True),
        youtube_transcript=_env_bool("YOUTUBE_TRANSCRIPT", True),
        youtube_transcript_limit=_env_int("YOUTUBE_TRANSCRIPT_LIMIT", 4),
        youtube_max_items=_env_int("YOUTUBE_MAX_ITEMS", 14),
        account_name=_env("WX_ACCOUNT_NAME", "柠萌博客"),
    )


# 给第一次配置的人看的清单：base_url 只写到 /v1
PROVIDER_EXAMPLES = """\
| 服务商 | AI_BASE_URL | 推荐 AI_MODEL |
| --- | --- | --- |
| DeepSeek | https://api.deepseek.com/v1 | deepseek-chat |
| 月之暗面 Kimi | https://api.moonshot.cn/v1 | kimi-k2-0905-preview |
| 阿里云百炼（通义） | https://dashscope.aliyuncs.com/compatible-mode/v1 | qwen-plus |
| 智谱 GLM | https://open.bigmodel.cn/api/paas/v4 | glm-4.6 |
| OpenRouter | https://openrouter.ai/api/v1 | deepseek/deepseek-chat |
"""
