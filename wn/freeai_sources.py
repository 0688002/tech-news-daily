"""免费 AI API 清单的数据：公开模型接口 + 人工维护的免费渠道清单 + 动态消息源。

额度与限制随时会变：清单只当索引用，每行都带官网入口，一切以官网控制台为准。
不收录「本地部署」与「新用户额度 / 体验金」类渠道，只留可长期或周期性免费调用的 API。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FreeFeed:
    name: str
    url: str
    region: str  # 国内 / 海外
    weight: float = 1.0
    limit: int = 8
    official: bool = False  # 模型厂商官方博客：放宽到「新模型发布」类消息


@dataclass(frozen=True)
class FreeTier:
    name: str
    region: str  # 国内 / 海外
    group: str  # 免费方式大类：长期免费模型 / 免费层（限速）/ 周期免费额度
    kind: str  # 免费方式细标签
    models: str  # 免费模型 / 免费内容
    quota: str  # 免费量 / 限速
    api_base: str
    console: str
    note: str = ""


# 免费方式大类的展示顺序
METHOD_GROUPS: tuple[str, ...] = (
    "长期免费模型",
    "免费层（限速）",
    "周期免费额度",
)

# ---------------------------------------------------------------- 模型池接口

OPENROUTER_API = "https://openrouter.ai/api/v1"
OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
MODELSCOPE_API = "https://api-inference.modelscope.cn/v1"
MODELSCOPE_MODELS = "https://api-inference.modelscope.cn/v1/models"
VERCEL_MODELS = "https://ai-gateway.vercel.sh/v1/models"
KILO_MODELS = "https://api.kilocode.ai/api/openrouter/v1/models"
OPENCODE_MODELS = "https://opencode.ai/zen/v1/models"
AIRFORCE_MODELS = "https://api.airforce/v1/models"
POLLINATIONS_MODELS = "https://text.pollinations.ai/models"

# ---------------------------------------------------------------- 动态消息源

# 多来源订阅：模型厂商博客 + 科技媒体 + 社区，单个源挂掉不影响整体
FEEDS: tuple[FreeFeed, ...] = (
    # ---------------- 国内 ----------------
    FreeFeed("量子位", "https://www.qbitai.com/feed", "国内", 1.15, 10),
    FreeFeed("InfoQ 中文", "https://www.infoq.cn/feed", "国内", 1.05, 10),
    FreeFeed("开源中国", "https://www.oschina.net/news/rss", "国内", 1.00, 10),
    FreeFeed("雷峰网", "https://www.leiphone.com/feed", "国内", 1.00, 8),
    FreeFeed("钛媒体", "https://www.tmtpost.com/rss.xml", "国内", 0.95, 8),
    FreeFeed("IT之家", "https://www.ithome.com/rss/", "国内", 1.00, 10),
    FreeFeed("爱范儿", "https://www.ifanr.com/feed", "国内", 0.95, 8),
    FreeFeed("掘金", "https://juejin.cn/rss", "国内", 0.95, 8),
    FreeFeed("少数派", "https://sspai.com/feed", "国内", 0.95, 6),
    FreeFeed("Solidot", "https://www.solidot.org/index.rss", "国内", 0.95, 6),
    # ---------------- 海外：模型厂商 / 开发者博客 ----------------
    FreeFeed("Qwen Blog", "https://qwenlm.github.io/blog/index.xml", "海外", 1.15, 8, official=True),
    FreeFeed("OpenAI News", "https://openai.com/news/rss.xml", "海外", 1.15, 8, official=True),
    FreeFeed("Google AI Blog", "https://blog.google/technology/ai/rss/", "海外", 1.15, 8, official=True),
    FreeFeed("Mistral News", "https://mistral.ai/news/rss.xml", "海外", 1.10, 6, official=True),
    FreeFeed("Ollama Blog", "https://ollama.com/blog/rss.xml", "海外", 1.10, 6, official=True),
    FreeFeed("Together AI Blog", "https://www.together.ai/blog/rss.xml", "海外", 1.05, 6, official=True),
    FreeFeed("Hugging Face Blog", "https://huggingface.co/blog/feed.xml", "海外", 1.10, 8, official=True),
    FreeFeed("Simon Willison", "https://simonwillison.net/atom/everything/", "海外", 1.10, 8),
    FreeFeed("GitHub Blog · AI", "https://github.blog/ai-and-ml/feed/", "海外", 1.00, 8),
    FreeFeed("Cloudflare Blog", "https://blog.cloudflare.com/rss/", "海外", 1.00, 8),
    FreeFeed("NVIDIA Blog", "https://blogs.nvidia.com/feed/", "海外", 1.00, 8),
    FreeFeed("AWS ML Blog", "https://aws.amazon.com/blogs/machine-learning/feed/", "海外", 0.95, 6),
    # ---------------- 海外：媒体 / 社区 ----------------
    FreeFeed("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/", "海外", 1.10, 10),
    FreeFeed("VentureBeat AI", "https://venturebeat.com/category/ai/feed/", "海外", 1.00, 8),
    FreeFeed("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "海外", 1.00, 8),
    FreeFeed("KDnuggets", "https://www.kdnuggets.com/feed", "海外", 0.95, 8),
    FreeFeed("MarkTechPost", "https://www.marktechpost.com/feed/", "海外", 0.95, 8),
    FreeFeed("r/LocalLLaMA", "https://www.reddit.com/r/LocalLLaMA/.rss", "海外", 1.05, 8),
)

# Hacker News Algolia 搜索：只收最近 72 小时内、命中免费 / 新模型关键词的帖子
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
    "free models",
    "free credits",
    "free inference",
    "free tokens",
    "openrouter free",
    "gemini api free",
    "groq free",
    "cerebras free",
    "github models",
    "api pricing cut",
    "open weights",
    "new model release",
)

# Google News RSS：本机网络可能不通，失败自动跳过；Actions 的海外 runner 一般可用
GOOGLE_NEWS = (
    ("免费 AI API", "zh-CN", "CN", "CN:zh-Hans", "国内"),
    ("大模型 免费额度", "zh-CN", "CN", "CN:zh-Hans", "国内"),
    ("AI 模型 免费 API", "zh-CN", "CN", "CN:zh-Hans", "国内"),
    ("大模型 API 降价", "zh-CN", "CN", "CN:zh-Hans", "国内"),
    ("开源 大模型 发布", "zh-CN", "CN", "CN:zh-Hans", "国内"),
    ("free AI API", "en-US", "US", "US:en", "海外"),
    ("free LLM API", "en-US", "US", "US:en", "海外"),
    ("OpenRouter free models", "en-US", "US", "US:en", "海外"),
    ("free AI model release", "en-US", "US", "US:en", "海外"),
    ("AI model free tier", "en-US", "US", "US:en", "海外"),
    ("open weights model release", "en-US", "US", "US:en", "海外"),
)

GOOGLE_NEWS_URL = (
    "https://news.google.com/rss/search?q={query}&hl={hl}&gl={gl}&ceid={ceid}"
)

OPENROUTER_ANNOUNCEMENTS = "https://openrouter.ai/announcements"

# 人工维护的免费渠道清单：只写相对稳定的入口与模式，具体数字以官网为准
FREE_TIERS: tuple[FreeTier, ...] = (
    # ---------------- 国内 ----------------
    FreeTier(
        "智谱开放平台", "国内", "长期免费模型", "免费模型",
        "GLM-4-Flash / GLM-4V-Flash 等 Flash 系列",
        "免费模型按并发限速，不按 token 计费",
        "https://open.bigmodel.cn/api/paas/v4",
        "https://open.bigmodel.cn",
    ),
    FreeTier(
        "百度千帆（文心）", "国内", "长期免费模型", "免费模型",
        "ERNIE-Speed / ERNIE-Lite 等轻量模型",
        "轻量模型免费，旗舰模型按量计费",
        "https://qianfan.baidubce.com/v2",
        "https://console.bce.baidu.com/qianfan/",
    ),
    FreeTier(
        "腾讯混元", "国内", "长期免费模型", "免费模型",
        "hunyuan-lite 等轻量模型",
        "轻量模型免费，高阶模型按量计费",
        "https://api.hunyuan.cloud.tencent.com/v1",
        "https://console.cloud.tencent.com/hunyuan",
    ),
    FreeTier(
        "讯飞星火", "国内", "长期免费模型", "免费模型",
        "Spark Lite",
        "Lite 版免费，按并发限速",
        "https://spark-api-open.xf-yun.com/v1",
        "https://console.xfyun.cn",
    ),
    FreeTier(
        "魔搭 ModelScope", "国内", "周期免费额度", "每日免费推理额度",
        "社区托管模型（见下方实时清单）",
        "社区版推理 API 有每日调用次数上限，适合低频率验证",
        "https://api-inference.modelscope.cn/v1",
        "https://modelscope.cn",
        "需要绑定阿里云账号并实名",
    ),
    # ---------------- 海外 ----------------
    FreeTier(
        "OpenRouter", "海外", "长期免费模型", "免费模型池（:free 后缀）",
        "带 :free 后缀的模型 + openrouter/free 路由（见下方实时清单）",
        "免费模型池按账号余额限速，日调用上限随充值变化",
        "https://openrouter.ai/api/v1",
        "https://openrouter.ai/models?max_price=0",
        "免费额度可能被用于改进服务，别喂敏感数据",
    ),
    FreeTier(
        "OpenCode Zen", "海外", "长期免费模型", "免费模型（-free 后缀）",
        "Big Pickle / DeepSeek-V4.1-Flash / Nemotron-3.5 等（见下方实时清单）",
        "带 -free 后缀的模型免费但限速，其他模型按量计费",
        "https://opencode.ai/zen/v1",
        "https://opencode.ai/zen",
        "OpenCode 聚合网关，部分 stealth 模型限时免费",
    ),
    FreeTier(
        "Vercel AI Gateway", "海外", "长期免费模型", "0 价模型",
        "Nemotron-3.5-Lightning / Flint / SubQ 等 0 价模型（见下方实时清单）",
        "输入输出标价均为 $0 的模型免费调用，其余按量；需 Vercel 账号",
        "https://ai-gateway.vercel.sh/v1",
        "https://vercel.com/ai-gateway",
    ),
    FreeTier(
        "Kilo Code Gateway", "海外", "长期免费模型", "isFree 免费模型",
        "Upstage Solar Mini / Nemotron / GLM-5.3 等（见下方实时清单）",
        "标记 isFree 的模型免费但限速，其他按量计费",
        "https://api.kilocode.ai/api/openrouter/v1",
        "https://kilocode.ai",
        "社区聚合网关，免费模型列表与 OpenRouter 有不少重合",
    ),
    FreeTier(
        "AirForce", "海外", "免费层（限速）", "free 档模型",
        "Mistral Large / Codestral / Ministral 等 Mistral 系列",
        "free 档限速免费，其余模型按量计费",
        "https://api.airforce/v1",
        "https://api.airforce",
        "社区聚合网关，free 档以 Mistral 系为主",
    ),
    FreeTier(
        "Pollinations", "海外", "免费层（限速）", "匿名免费模型",
        "openai-fast（GPT-6 Luna）",
        "匿名档免注册但限速，适合测试",
        "https://text.pollinations.ai/openai",
        "https://pollinations.ai",
        "社区免费代理，稳定性有限",
    ),
    FreeTier(
        "Google AI Studio（Gemini API）", "海外", "免费层（限速）", "免费层",
        "Gemini Flash / Flash-Lite 系列",
        "免费层按 RPM / RPD 限速，额度随模型调整",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "https://aistudio.google.com/apikey",
        "兼容 OpenAI 协议的端点",
    ),
    FreeTier(
        "Groq", "海外", "免费层（限速）", "免费层",
        "Llama / Qwen / GPT-OSS 等开源模型",
        "免费层按 RPM / RPD / TPM 限速",
        "https://api.groq.com/openai/v1",
        "https://console.groq.com/keys",
    ),
    FreeTier(
        "Mistral La Plateforme", "海外", "免费层（限速）", "免费实验层",
        "Mistral 系列 + 部分开源模型",
        "免费实验层限速，适合开发测试",
        "https://api.mistral.ai/v1",
        "https://console.mistral.ai",
    ),
    FreeTier(
        "Cerebras", "海外", "免费层（限速）", "免费层",
        "Llama / Qwen 等高速推理模型",
        "免费层按每分钟 token 数与日上限限速",
        "https://api.cerebras.ai/v1",
        "https://cloud.cerebras.ai",
    ),
    FreeTier(
        "GitHub Models", "海外", "周期免费额度", "每日免费请求",
        "OpenAI / Llama / Mistral 等模型集市",
        "按模型给出每日免费请求数，用 GitHub 账号即可换 Token",
        "https://models.github.ai/inference",
        "https://github.com/marketplace/models",
    ),
    FreeTier(
        "Cloudflare Workers AI", "海外", "周期免费额度", "每日免费额度",
        "托管开源模型 + 图像/语音模型",
        "每天赠送免费推理额度，超出按量计费",
        "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1",
        "https://dash.cloudflare.com",
        "需要替换 {account_id}",
    ),
    FreeTier(
        "Hugging Face Inference Providers", "海外", "周期免费额度", "每月免费额度",
        "托管开源模型（路由到各家推理商）",
        "每月赠送额度，PRO 账号更高",
        "https://router.huggingface.co/v1",
        "https://huggingface.co/settings/tokens",
    ),
)

CATALOG_DISCLAIMER = "额度、限速与条款随时调整，以各平台官网控制台为准。"
