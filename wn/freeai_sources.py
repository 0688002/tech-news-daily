"""免费 AI API 日报的信息源：RSS 订阅、HN 搜索词、人工维护的免费额度清单。

额度与限制随时会变：清单只当索引用，每行都带官网入口，正文一律以官网为准。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FreeFeed:
    name: str
    url: str
    region: str  # 国内 / 海外
    weight: float = 1.0
    limit: int = 10


@dataclass(frozen=True)
class FreeTier:
    name: str
    region: str  # 国内 / 海外
    kind: str  # 免费模型 / 免费额度 / 体验金 / 本地免费
    models: str
    quota: str
    api_base: str
    console: str
    note: str = ""


# 实测可用的 RSS / Atom：单个源挂掉不影响整轮
FEEDS: tuple[FreeFeed, ...] = (
    # 国内
    FreeFeed("量子位", "https://www.qbitai.com/feed", "国内", 1.15, 10),
    FreeFeed("量子位·资讯", "https://www.qbitai.com/category/资讯/feed", "国内", 1.05, 8),
    FreeFeed("InfoQ 中文", "https://www.infoq.cn/feed", "国内", 1.05, 10),
    FreeFeed("开源中国", "https://www.oschina.net/news/rss", "国内", 1.00, 12),
    FreeFeed("雷峰网", "https://www.leiphone.com/feed", "国内", 1.00, 8),
    FreeFeed("钛媒体", "https://www.tmtpost.com/rss.xml", "国内", 0.95, 8),
    FreeFeed("IT之家", "https://www.ithome.com/rss/", "国内", 1.00, 10),
    FreeFeed("爱范儿", "https://www.ifanr.com/feed", "国内", 0.95, 8),
    FreeFeed("掘金", "https://juejin.cn/rss", "国内", 0.95, 10),
    FreeFeed("少数派", "https://sspai.com/feed", "国内", 0.95, 8),
    # 海外
    FreeFeed("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/", "海外", 1.10, 10),
    FreeFeed("VentureBeat AI", "https://venturebeat.com/category/ai/feed/", "海外", 1.00, 8),
    FreeFeed("Google AI Blog", "https://blog.google/technology/ai/rss/", "海外", 1.10, 8),
    FreeFeed("OpenAI News", "https://openai.com/news/rss.xml", "海外", 1.05, 6),
    FreeFeed("Ollama Blog", "https://ollama.com/blog/rss.xml", "海外", 1.05, 5),
    FreeFeed("Simon Willison", "https://simonwillison.net/atom/everything/", "海外", 1.05, 8),
    FreeFeed("GitHub Blog · AI", "https://github.blog/ai-and-ml/feed/", "海外", 1.00, 8),
    FreeFeed("Cloudflare Blog", "https://blog.cloudflare.com/rss/", "海外", 1.00, 8),
    FreeFeed("NVIDIA Blog", "https://blogs.nvidia.com/feed/", "海外", 1.00, 6),
    FreeFeed("AWS ML Blog", "https://aws.amazon.com/blogs/machine-learning/feed/", "海外", 1.00, 6),
    FreeFeed("KDnuggets", "https://www.kdnuggets.com/feed", "海外", 0.95, 8),
    FreeFeed("MarkTechPost", "https://www.marktechpost.com/feed/", "海外", 0.95, 8),
    FreeFeed("Hugging Face Blog", "https://huggingface.co/blog/feed.xml", "海外", 1.00, 6),
    FreeFeed("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "海外", 1.00, 6),
    FreeFeed("Mistral News", "https://mistral.ai/news/rss.xml", "海外", 1.00, 5),
    FreeFeed("r/LocalLLaMA", "https://www.reddit.com/r/LocalLLaMA/.rss", "海外", 1.00, 8),
)

REGION_FLAGS = {"国内": "🇨🇳", "海外": "🌍"}

# Hacker News Algolia 搜索：只收最近 72 小时内、命中免费 API 关键词的帖子，
# 用相关性排序而不是时间排序，避免被低分灌水帖占满
HN_SEARCH = (
    "https://hn.algolia.com/api/v1/search"
    "?query={query}&tags=story&hitsPerPage=25"
    "&numericFilters=created_at_i%3E{since}"
)

HN_QUERIES: tuple[str, ...] = (
    "free api",
    "free llm",
    "free tier",
    "free model",
    "free tokens",
    "free credits",
    "LLM API",
    "inference API",
    "api pricing",
    "openrouter",
    "gemini api",
    "groq",
    "cerebras",
    "together ai",
    "github models",
    "deepseek api",
    "qwen api",
)

# Google News RSS：本机网络可能不通，失败自动跳过；Actions 的美区 runner 一般可用
GOOGLE_NEWS = (
    ("免费 AI API", "zh-CN", "CN", "zh-Hans", "国内"),
    ("大模型 免费额度", "zh-CN", "CN", "zh-Hans", "国内"),
    ("大模型 API 限免", "zh-CN", "CN", "zh-Hans", "国内"),
    ('"free API" AI', "en-US", "US", "en", "海外"),
    ("free LLM API", "en-US", "US", "en", "海外"),
    ("OpenRouter free models", "en-US", "US", "en", "海外"),
    ("Gemini API free tier", "en-US", "US", "en", "海外"),
    ("free AI API tokens", "en-US", "US", "en", "海外"),
)

GOOGLE_NEWS_URL = (
    "https://news.google.com/rss/search?q={query}&hl={hl}&gl={gl}&ceid={gl}:{ceid}"
)

OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
MODELSCOPE_MODELS = "https://api-inference.modelscope.cn/v1/models"

# 人工维护的免费额度清单：只写相对稳定的入口与模式，具体数字以官网为准
FREE_TIERS: tuple[FreeTier, ...] = (
    # ---------------- 国内 ----------------
    FreeTier(
        "智谱开放平台", "国内", "免费模型",
        "GLM-4-Flash / GLM-4V-Flash 等 Flash 系列",
        "免费模型按并发限速，不按 token 计费",
        "https://open.bigmodel.cn/api/paas/v4",
        "https://open.bigmodel.cn",
    ),
    FreeTier(
        "阿里云百炼（通义千问）", "国内", "免费额度",
        "通义千问全系",
        "新用户每个模型有免费 token 额度，有效期约 180 天",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "https://bailian.console.aliyun.com",
        "兼容 OpenAI 协议，改 base_url 即可",
    ),
    FreeTier(
        "百度千帆（文心）", "国内", "免费模型",
        "ERNIE-Speed / ERNIE-Lite 等轻量模型",
        "轻量模型免费，旗舰模型按量计费",
        "https://qianfan.baidubce.com/v2",
        "https://console.bce.baidu.com/qianfan/",
    ),
    FreeTier(
        "火山方舟（豆包）", "国内", "免费额度",
        "豆包系列模型",
        "新用户每个模型有免费 token 额度，可用于推理与 Agent",
        "https://ark.cn-beijing.volces.com/api/v3",
        "https://console.volcengine.com/ark",
        "需要先在控制台创建推理接入点",
    ),
    FreeTier(
        "腾讯混元", "国内", "免费模型",
        "hunyuan-lite 等轻量模型",
        "轻量模型免费，高阶模型按量计费",
        "https://api.hunyuan.cloud.tencent.com/v1",
        "https://console.cloud.tencent.com/hunyuan",
    ),
    FreeTier(
        "讯飞星火", "国内", "免费模型",
        "Spark Lite",
        "Lite 版免费，按并发限速",
        "https://spark-api-open.xf-yun.com/v1",
        "https://console.xfyun.cn",
    ),
    FreeTier(
        "硅基流动 SiliconFlow", "国内", "免费模型 + 体验金",
        "部分开源模型（Qwen / DeepSeek 蒸馏版等）",
        "注册送体验金，部分小参数开源模型长期免费",
        "https://api.siliconflow.cn/v1",
        "https://cloud.siliconflow.cn",
    ),
    FreeTier(
        "魔搭 ModelScope", "国内", "免费推理 API",
        "社区托管模型",
        "社区版推理 API 有每日调用次数上限，适合低频率验证",
        "https://api-inference.modelscope.cn/v1",
        "https://modelscope.cn",
        "需要绑定阿里云账号并实名",
    ),
    FreeTier(
        "MiniMax 开放平台", "国内", "体验金",
        "abab / MiniMax 系列",
        "新用户注册赠送体验额度，之后按量计费",
        "https://api.minimax.chat/v1",
        "https://platform.minimaxi.com",
    ),
    FreeTier(
        "月之暗面 Kimi", "国内", "体验金",
        "Kimi 系列",
        "开放平台新用户赠送额度，无长期免费模型",
        "https://api.moonshot.cn/v1",
        "https://platform.moonshot.cn",
    ),
    # ---------------- 海外 ----------------
    FreeTier(
        "OpenRouter", "海外", "免费模型池",
        "带 :free 后缀的模型 + openrouter/free 路由",
        "免费模型池按账号余额限速，日调用上限随充值变化",
        "https://openrouter.ai/api/v1",
        "https://openrouter.ai/models?max_price=0",
        "免费额度可能被用于改进服务，别喂敏感数据",
    ),
    FreeTier(
        "Google AI Studio（Gemini API）", "海外", "免费层",
        "Gemini Flash / Flash-Lite 系列",
        "免费层按 RPM / RPD 限速，额度随模型调整",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "https://aistudio.google.com/apikey",
        "兼容 OpenAI 协议的端点",
    ),
    FreeTier(
        "Groq", "海外", "免费层",
        "Llama / Qwen / GPT-OSS 等开源模型",
        "免费层按 RPM / RPD / TPM 限速",
        "https://api.groq.com/openai/v1",
        "https://console.groq.com/keys",
    ),
    FreeTier(
        "Mistral La Plateforme", "海外", "免费实验层",
        "Mistral 系列 + 部分开源模型",
        "免费实验层限速，适合开发测试",
        "https://api.mistral.ai/v1",
        "https://console.mistral.ai",
    ),
    FreeTier(
        "Cerebras", "海外", "免费层",
        "Llama / Qwen 等高速推理模型",
        "免费层按每分钟 token 数与日上限限速",
        "https://api.cerebras.ai/v1",
        "https://cloud.cerebras.ai",
    ),
    FreeTier(
        "GitHub Models", "海外", "免费额度",
        "OpenAI / Llama / Mistral 等模型集市",
        "按模型给出每日免费请求数，用 GitHub 账号即可换 Token",
        "https://models.github.ai/inference",
        "https://github.com/marketplace/models",
    ),
    FreeTier(
        "Cloudflare Workers AI", "海外", "每日免费额度",
        "托管开源模型 + 图像/语音模型",
        "每天赠送免费推理额度，超出按量计费",
        "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1",
        "https://dash.cloudflare.com",
        "需要替换 {account_id}",
    ),
    FreeTier(
        "Together AI", "海外", "免费模型 + 体验金",
        "部分开源模型免费端点 + 新用户试用金",
        "免费端点限速，试用金按量消耗",
        "https://api.together.xyz/v1",
        "https://api.together.ai",
    ),
    FreeTier(
        "Hugging Face Inference Providers", "海外", "每月免费额度",
        "托管开源模型（路由到各家推理商）",
        "每月赠送额度，PRO 账号更高",
        "https://router.huggingface.co/v1",
        "https://huggingface.co/settings/tokens",
    ),
    FreeTier(
        "Cohere", "海外", "免费试用 Key",
        "Command / Embed / Rerank 系列",
        "Trial Key 限速且仅限非商用评估",
        "https://api.cohere.com/v2",
        "https://dashboard.cohere.com/api-keys",
    ),
    FreeTier(
        "NVIDIA NIM", "海外", "免费 API Credits",
        "NVIDIA 托管开源模型",
        "注册赠送 API credits，用完按量计费",
        "https://integrate.api.nvidia.com/v1",
        "https://build.nvidia.com",
    ),
    FreeTier(
        "Ollama（本地部署）", "海外", "本地免费",
        "Llama / Qwen / Gemma 等开源模型",
        "跑在自己机器上，不产生 API 费用，只耗本地算力",
        "http://localhost:11434/v1",
        "https://ollama.com/download",
        "兼容 OpenAI 协议，适合离线/隐私场景",
    ),
)

CATALOG_DISCLAIMER = "额度、限速与条款随时调整，以各平台官网控制台为准。"
