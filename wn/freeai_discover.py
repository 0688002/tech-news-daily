"""免费渠道的自动发现：以 LiteLLM 价格表为主干，可追加清单兜底。

思路：不写死渠道名单。LiteLLM 的价格表同时给出「哪些平台存在」和「每个模型的价格」，
凡是平台下有输入、输出成本都为 0 的对话模型，就把这个平台认定为当期的一条免费渠道。
国内平台基本进不了这张表，所以另留一份可追加清单（`CURATED_CHANNELS`）兜底。

GitHub 原生地址在国内经常连不上，这里会先直连，失败后依次尝试环境变量里的代理。
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from .common import get, log, session
from .freeai_quota import quota_for

# LiteLLM 维护的全量模型价格表（含 litellm_provider 与 token 成本）
LITELLM_PRICES_URL = (
    "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"
)
# 价格表体积大、上游偶发抽风：落一份本地缓存，同一天重复生成不必重下
_CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache"
_CACHE_PATH = _CACHE_DIR / "litellm_prices.json"
_CACHE_TTL = 12 * 3600

# provider 标识 → (展示名, 地区, 控制台入口)
PROVIDER_INFO: dict[str, tuple[str, str, str]] = {
    "openrouter": ("OpenRouter", "海外", "https://openrouter.ai/settings/keys"),
    "groq": ("Groq", "海外", "https://console.groq.com/keys"),
    "cerebras": ("Cerebras", "海外", "https://cloud.cerebras.ai"),
    "mistral": ("Mistral La Plateforme", "海外", "https://console.mistral.ai"),
    "github": ("GitHub Models", "海外", "https://github.com/marketplace/models"),
    "github_copilot": ("GitHub Copilot", "海外", "https://github.com/features/copilot"),
    "cloudflare": ("Cloudflare Workers AI", "海外", "https://dash.cloudflare.com"),
    "huggingface": ("Hugging Face Inference Providers", "海外", "https://huggingface.co/settings/tokens"),
    "nvidia_nim": ("NVIDIA NIM", "海外", "https://build.nvidia.com"),
    "together_ai": ("Together AI", "海外", "https://api.together.ai"),
    "fireworks_ai": ("Fireworks AI", "海外", "https://fireworks.ai/account/api-keys"),
    "deepinfra": ("DeepInfra", "海外", "https://deepinfra.com/dash/api_keys"),
    "hyperbolic": ("Hyperbolic", "海外", "https://app.hyperbolic.xyz/settings"),
    "sambanova": ("SambaNova", "海外", "https://cloud.sambanova.ai/apis"),
    "lambda_ai": ("Lambda Inference API", "海外", "https://cloud.lambda.ai/api-keys"),
    "xai": ("xAI", "海外", "https://console.x.ai"),
    "gemini": ("Google Gemini API", "海外", "https://aistudio.google.com/apikey"),
    "vertex_ai-language-models": ("Vertex AI", "海外", "https://console.cloud.google.com/vertex-ai"),
    "ollama": ("Ollama", "海外", "https://ollama.com/settings/keys"),
    "openai": ("OpenAI", "海外", "https://platform.openai.com/api-keys"),
    "cohere": ("Cohere", "海外", "https://dashboard.cohere.com/api-keys"),
    "cohere_chat": ("Cohere", "海外", "https://dashboard.cohere.com/api-keys"),
    "novita": ("Novita AI", "海外", "https://novita.ai/settings/key-management"),
    "gigachat": ("GigaChat", "海外", "https://developers.sber.ru/studio"),
    "publicai": ("PublicAI", "海外", "https://publicai.co"),
    "sarvam": ("Sarvam AI", "海外", "https://dashboard.sarvam.ai"),
    "codestral": ("Mistral La Plateforme", "海外", "https://console.mistral.ai"),
    "text-completion-codestral": ("Mistral La Plateforme", "海外", "https://console.mistral.ai"),
    "perplexity": ("Perplexity", "海外", "https://www.perplexity.ai/settings/api"),
    # 国内
    "zai": ("智谱开放平台", "国内", "https://open.bigmodel.cn/usercenter/apikeys"),
    "zhipu": ("智谱开放平台", "国内", "https://open.bigmodel.cn/usercenter/apikeys"),
    "volcengine": ("火山方舟", "国内", "https://console.volcengine.com/ark"),
    "moonshot": ("月之暗面（Kimi）", "国内", "https://platform.moonshot.cn/console/api-keys"),
    "deepseek": ("DeepSeek", "国内", "https://platform.deepseek.com/api_keys"),
    "dashscope": ("阿里云百炼", "国内", "https://bailian.console.aliyun.com"),
    "minimax": ("MiniMax", "国内", "https://platform.minimaxi.com"),
    "stepfun": ("阶跃星辰", "国内", "https://platform.stepfun.com"),
    "spark": ("讯飞星火", "国内", "https://console.xfyun.cn"),
    "hunyuan": ("腾讯混元", "国内", "https://console.cloud.tencent.com/hunyuan"),
    "qianfan": ("百度千帆", "国内", "https://console.bce.baidu.com/qianfan/"),
    "siliconflow": ("硅基流动", "国内", "https://cloud.siliconflow.cn/account/ak"),
}

# 这些平台「0 价」的含义不是「人人可免费调用」：
# 本地自建运行时、云端专属部署、追问付费产品内嵌、监管受限地区服务。
DENY_PROVIDERS: frozenset[str] = frozenset(
    {
        # 本地运行时：价格 0 只是没算电费
        "ollama", "lemonade", "lm_studio", "llamacpp", "vllm", "triton", "petals",
        # 云厂商专属部署 / 企业环境
        "bedrock", "bedrock_converse", "sagemaker", "databricks", "azure", "azure_ai",
        "azure_text", "azure_audio", "azure_ai_agents", "watsonx", "vertex_ai",
        "vertex_ai-llama_models", "vertex_ai-vision-models", "vertex_ai-embedding-models",
        "custom_openai", "openai_like_embedding", "replicate", "clarifai", "nlp_cloud",
        # 付费产品的内嵌模型（有 Office / 订阅才有）
        "microsoft_365_copilot",
        # 语音 / 搜索 / 非对话
        "assemblyai", "deepgram", "elevenlabs", "lmnt", "anthropic", "ai21",
        # 受监管地区服务，国内不可用
        "gigachat", "sarvam",
        # 只是把别家的模型转发出来，免费额度属于原厂，单列会误导成独立渠道
        "perplexity_orchestrator",
    }
)

# 定价档位伪键、云厂商的 LoRA 占位项：不是具体可调的模型
_PSEUDO_MODEL_RE = re.compile(r"-default$|^system\.ai\.|\bvision-preview\b", re.I)
_NON_CHAT_RE = re.compile(
    r"embed|rerank|moderation|whisper|tts|audio|speech|image|dall|stable-diffusion|"
    r"flux|video|sora|lyria|suno|ocr|realtime|transcribe|guard|safety|bge|clip|[-_]lora\b",
    re.I,
)

# 同一家平台在价格表里可能有多个 provider 键，按展示名归并
_NAME_ALIASES = {
    "Mistral La Plateforme": "Mistral",
    "Cohere": "Cohere",
}


# 国内平台基本不进 LiteLLM，这里兜底保留；只写相对稳定的入口，具体额度以官网为准。
# 加新渠道只往这里追加一条即可，不用改任何逻辑。
CURATED_CHANNELS: tuple[dict, ...] = (
    {
        "name": "智谱开放平台",
        "region": "国内",
        "method": "长期免费模型",
        "models": "GLM-4.x-Flash 系列",
        "quota": "免费模型按并发限速，不按 token 计费",
        "api_base": "https://open.bigmodel.cn/api/paas/v4",
        "console": "https://open.bigmodel.cn",
        "note": "",
    },
    {
        "name": "魔搭 ModelScope",
        "region": "国内",
        "method": "每日免费额度",
        "models": "社区托管开源模型（见免费模型清单）",
        "quota": "社区版推理 API 有每日调用次数上限",
        "api_base": "https://api-inference.modelscope.cn/v1",
        "console": "https://modelscope.cn",
        "note": "需要绑定阿里云账号并实名",
    },
    {
        "name": "百度千帆（文心）",
        "region": "国内",
        "method": "长期免费模型",
        "models": "ERNIE-Speed 等轻量模型",
        "quota": "轻量模型免费，旗舰模型按量计费",
        "api_base": "https://qianfan.baidubce.com/v2",
        "console": "https://console.bce.baidu.com/qianfan/",
        "note": "",
    },
    {
        "name": "讯飞星火",
        "region": "国内",
        "method": "长期免费模型",
        "models": "Spark Lite",
        "quota": "Lite 版免费，按并发限速",
        "api_base": "https://spark-api-open.xf-yun.com/v1",
        "console": "https://console.xfyun.cn",
        "note": "",
    },
    {
        "name": "腾讯混元",
        "region": "国内",
        "method": "长期免费模型",
        "models": "hunyuan-lite 等轻量模型",
        "quota": "轻量模型免费，高阶模型按量计费",
        "api_base": "https://api.hunyuan.cloud.tencent.com/v1",
        "console": "https://console.cloud.tencent.com/hunyuan",
        "note": "",
    },
    {
        "name": "硅基流动 SiliconFlow",
        "region": "国内",
        "method": "长期免费模型",
        "models": "部分开源模型的小参数版本",
        "quota": "标注免费的模型限速调用",
        "api_base": "https://api.siliconflow.cn/v1",
        "console": "https://cloud.siliconflow.cn/account/ak",
        "note": "",
    },
)


# ---------------------------------------------------------------- 价格表读取

def _proxy_candidates() -> list[str | None]:
    """代理候选：环境变量优先，再兜底常见的本地代理端口；第一个是直连。"""
    candidates: list[str | None] = [None]
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy"):
        value = os.environ.get(key)
        if value and value not in candidates:
            candidates.append(value)
    for port in (7897, 7890, 10809):
        url = f"http://127.0.0.1:{port}"
        if url not in candidates:
            candidates.append(url)
    return candidates


def _download_price_table() -> dict:
    """先直连再逐级走代理，各自多重试；GitHub 在国内常被墙，必须留代理后路。"""
    last_error: Exception | None = None
    for proxy in _proxy_candidates():
        proxies = {"http": proxy, "https": proxy} if proxy else None
        for attempt in range(2):
            try:
                resp = get(
                    LITELLM_PRICES_URL,
                    timeout=60,
                    retries=1,
                    proxies=proxies,
                    stream=True,
                )
                resp.raise_for_status()
                chunks: list[bytes] = []
                for chunk in resp.iter_content(1 << 16):
                    if chunk:
                        chunks.append(chunk)
                body = b"".join(chunks)
                if len(body) < 1_000_000:
                    raise ValueError(f"价格表体积异常（{len(body)} 字节）")
                table = json.loads(body.decode("utf-8"))
                if not isinstance(table, dict) or len(table) < 1000:
                    raise ValueError(f"价格表条目异常（{len(table)} 条）")
                log(f"  价格表已更新：{len(table)} 条，{len(body) / 1024 / 1024:.1f} MB（{proxy or '直连'}）")
                return table
            except Exception as exc:
                last_error = exc
    raise last_error or RuntimeError("价格表下载失败")


def _load_price_table() -> dict:
    """读价格表：12 小时内的缓存直接用，否则重下；重下失败就沿用旧缓存。"""
    if _CACHE_PATH.exists():
        try:
            if time.time() - _CACHE_PATH.stat().st_mtime < _CACHE_TTL:
                return json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        table = _download_price_table()
        try:
            _CACHE_DIR.mkdir(parents=True, exist_ok=True)
            _CACHE_PATH.write_text(json.dumps(table), encoding="utf-8")
        except Exception:
            pass
        return table
    except Exception as exc:
        log(f"  [提示] 价格表拉取失败，沿用本地缓存：{type(exc).__name__} {str(exc)[:70]}")
        if _CACHE_PATH.exists():
            try:
                return json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}


def _zero_cost(entry: dict) -> bool:
    """输入、输出成本都明确为 0 才算免费（缺字段不算，避免把「未填价」误判成免费）。"""
    cost_in = entry.get("input_cost_per_token")
    cost_out = entry.get("output_cost_per_token")
    if cost_in is None or cost_out is None:
        return False
    try:
        return float(cost_in) == 0.0 and float(cost_out) == 0.0
    except (TypeError, ValueError):
        return False


def _pretty(provider: str) -> str:
    words = provider.replace("-", "_").split("_")
    return " ".join(w.capitalize() for w in words if w)


# ---------------------------------------------------------------- 渠道推导

def discover_channels(prev: dict | None = None) -> list[dict]:
    """推导当期免费渠道：价格表自动发现 + 国内兜底清单，并标出本期新出现的渠道。"""
    prev_channels = (prev or {}).get("channels") or {}
    prev_names = {
        str(ch.get("name") or "")
        for ch in (prev_channels.get("国内") or []) + (prev_channels.get("海外") or [])
        if ch.get("name")
    }

    table = _load_price_table()
    # provider → 该平台下的零价对话模型名
    by_provider: dict[str, set[str]] = {}
    for key, entry in table.items():
        if key == "sample_spec" or not isinstance(entry, dict):
            continue
        provider = str(entry.get("litellm_provider") or "").strip()
        if not provider or provider in DENY_PROVIDERS:
            continue
        if str(entry.get("mode") or "chat").lower() not in {"chat", "completion"}:
            continue
        if not _zero_cost(entry):
            continue
        model_name = key.split("/")[-1]
        if _PSEUDO_MODEL_RE.search(model_name) or _NON_CHAT_RE.search(model_name):
            continue
        by_provider.setdefault(provider, set()).add(model_name)

    # 同一家平台的多个 provider 键按展示名合并
    grouped: dict[str, dict] = {}
    for provider, models in by_provider.items():
        info = PROVIDER_INFO.get(provider)
        display = info[0] if info else _pretty(provider)
        display = _NAME_ALIASES.get(display, display)
        region = info[1] if info else "海外"
        console = info[2] if info else ""
        slot = grouped.setdefault(
            display,
            {"name": display, "region": region, "console": console, "models": set()},
        )
        slot["models"] |= models
        if info:
            slot["console"] = slot["console"] or console

    rows: list[dict] = []
    for slot in grouped.values():
        models = sorted(slot["models"])
        shown = "、".join(models[:3])
        if len(models) > 3:
            shown += f" 等 {len(models)} 个"
        quota = quota_for(slot["name"], slot["console"])
        rows.append(
            {
                "name": slot["name"],
                "region": slot["region"],
                "group": "长期免费模型",
                "method": quota["kind"],
                "models": shown,
                "quota": quota["quota"],
                "quota_source": quota["quota_source"],
                "quota_checked": quota["quota_checked"],
                "api_base": "",
                "console": slot["console"],
                "note": "",
                "auto": True,
                "is_new": slot["name"] not in prev_names,
            }
        )

    # 国内兜底清单：已被自动发现覆盖的跳过，不重复展示
    auto_names = {row["name"] for row in rows}
    for channel in CURATED_CHANNELS:
        if channel["name"] in auto_names:
            continue
        row = dict(channel)
        quota = quota_for(channel["name"], channel.get("console", ""))
        row.update(
            {
                "group": "长期免费模型",
                "method": quota["kind"],
                "quota": quota["quota"],
                "quota_source": quota["quota_source"],
                "quota_checked": quota["quota_checked"],
                "auto": False,
                "is_new": channel["name"] not in prev_names,
            }
        )
        rows.append(row)

    rows.sort(key=lambda r: (r["region"] != "国内", r["name"]))
    auto_count = sum(1 for row in rows if row.get("auto"))
    log(f"免费渠道：价格表自动发现 {auto_count} 家，兜底清单 {len(rows) - auto_count} 家")
    return rows
