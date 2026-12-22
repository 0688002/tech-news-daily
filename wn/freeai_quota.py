"""免费平台额度表：每个模型旁边直接标明所在平台能免费用多少。

额度数字没有统一接口可查，只能从各平台官方文档 / 定价页核对后登记在这里，
每条都带官方出处和核对日期。自动发现出来的新平台如果没有登记，会给出
「限速免费，以控制台为准」的兜底说明，而不是编一个数字。
"""
from __future__ import annotations

# 本批额度条目的核对日期
QUOTA_CHECKED = "2026-12-22"

# 平台展示名 → 额度条目
# kind：长期免费模型 / 免费层（限速） / 每日免费额度 / 周期免费额度
PLATFORMS: dict[str, dict] = {
    # ---------------- 模型池来源平台 ----------------
    "OpenRouter": {
        "kind": "免费层（限速）",
        "quota": "免费模型 20 次/分；累计充值 <$10 时 50 次/天，≥$10 时 1000 次/天",
        "source": "https://openrouter.ai/docs/api-reference/limits",
    },
    "魔搭 ModelScope": {
        "kind": "每日免费额度",
        "quota": "社区推理 API 每日免费调用，需绑定阿里云并实名；单模型上限见模型页",
        "source": "https://modelscope.cn/docs/model-service/API-Inference/intro",
    },
    "Vercel AI Gateway": {
        "kind": "周期免费额度",
        "quota": "每月 $5 免费额度，仅限 Free Tier 模型；按模型限速",
        "source": "https://vercel.com/docs/ai-gateway/pricing",
    },
    "Kilo Code Gateway": {
        "kind": "免费层（限速）",
        "quota": "isFree 模型限速免费，具体数值以平台为准",
        "source": "https://kilocode.ai",
    },
    "OpenCode Zen": {
        "kind": "免费层（限速）",
        "quota": "free 档模型限速免费；免费对话模型需在 OpenCode 客户端内调用",
        "source": "https://opencode.ai/docs/zen/",
    },
    "AirForce": {
        "kind": "免费层（限速）",
        "quota": "free 档限速免费，具体数值以平台为准",
        "source": "https://api.airforce",
    },
    "Pollinations": {
        "kind": "免费层（限速）",
        "quota": "匿名档免注册限速调用",
        "source": "https://pollinations.ai",
    },
    # ---------------- 价格表自动发现 / 国内兜底 ----------------
    "智谱开放平台": {
        "kind": "长期免费模型",
        "quota": "GLM Flash 系列免费，按并发限速，不按 token 计费",
        "source": "https://open.bigmodel.cn",
    },
    "火山方舟": {
        "kind": "长期免费模型",
        "quota": "0 价模型按平台限速，免费额度以控制台为准",
        "source": "https://console.volcengine.com/ark",
    },
    "百度千帆（文心）": {
        "kind": "长期免费模型",
        "quota": "轻量模型免费，旗舰模型按量计费",
        "source": "https://console.bce.baidu.com/qianfan/",
    },
    "硅基流动 SiliconFlow": {
        "kind": "长期免费模型",
        "quota": "标注免费的模型限速调用",
        "source": "https://cloud.siliconflow.cn/account/ak",
    },
    "腾讯混元": {
        "kind": "长期免费模型",
        "quota": "轻量模型免费，高阶模型按量计费",
        "source": "https://console.cloud.tencent.com/hunyuan",
    },
    "讯飞星火": {
        "kind": "长期免费模型",
        "quota": "Lite 版免费，按并发限速",
        "source": "https://console.xfyun.cn",
    },
    "Cohere": {
        "kind": "免费层（限速）",
        "quota": "Trial key 免费但限流，生产 key 按量计费",
        "source": "https://docs.cohere.com/docs/rate-limits",
    },
    "Google Gemini API": {
        "kind": "免费层（限速）",
        "quota": "免费层按模型限 RPM / TPM / RPD，具体数值见 AI Studio 限流页",
        "source": "https://ai.google.dev/gemini-api/docs/rate-limits",
    },
    "Mistral": {
        "kind": "免费层（限速）",
        "quota": "0 价模型按平台限速，免费额度以控制台为准",
        "source": "https://docs.mistral.ai/deployment/laplateforme/tier/",
    },
    "PublicAI": {
        "kind": "长期免费模型",
        "quota": "0 价模型免费，额度以平台为准",
        "source": "https://publicai.co",
    },
    "Together AI": {
        "kind": "免费层（限速）",
        "quota": "0 价模型免费，额度以平台为准",
        "source": "https://docs.together.ai/docs/rate-limits",
    },
}

# 模型来源短名 → 平台展示名（模型表里 sources 用的是短名）
SOURCE_ALIASES: dict[str, str] = {
    "魔搭": "魔搭 ModelScope",
    "Vercel": "Vercel AI Gateway",
    "Kilo": "Kilo Code Gateway",
    "OpenCode": "OpenCode Zen",
}

# 模型来源平台补进渠道表时用的入口信息
SOURCE_CHANNELS: dict[str, dict] = {
    "OpenRouter": {
        "region": "海外",
        "api_base": "https://openrouter.ai/api/v1",
        "console": "https://openrouter.ai/models?max_price=0",
        "note": "",
    },
    "魔搭": {
        "region": "国内",
        "api_base": "https://api-inference.modelscope.cn/v1",
        "console": "https://modelscope.cn",
        "note": "需要绑定阿里云账号并实名",
    },
    "Vercel": {
        "region": "海外",
        "api_base": "https://ai-gateway.vercel.sh/v1",
        "console": "https://vercel.com/ai-gateway",
        "note": "",
    },
    "Kilo": {
        "region": "海外",
        "api_base": "https://api.kilocode.ai/api/openrouter/v1",
        "console": "https://kilocode.ai",
        "note": "",
    },
    "OpenCode": {
        "region": "海外",
        "api_base": "https://opencode.ai/zen/v1",
        "console": "https://opencode.ai/zen",
        "note": "",
    },
    "AirForce": {
        "region": "海外",
        "api_base": "https://api.airforce/v1",
        "console": "https://api.airforce",
        "note": "",
    },
    "Pollinations": {
        "region": "海外",
        "api_base": "https://text.pollinations.ai/openai",
        "console": "https://pollinations.ai",
        "note": "",
    },
}

DEFAULT_QUOTA = "限速免费，具体额度以控制台为准"


def platform_name(source: str) -> str:
    """模型来源短名转平台展示名。"""
    key = str(source or "")
    return SOURCE_ALIASES.get(key, key)


def quota_for(name: str, console: str = "") -> dict:
    """取平台额度条目；没登记的平台返回兜底说明，不编造数字。"""
    entry = PLATFORMS.get(name)
    if entry:
        return {
            "kind": entry["kind"],
            "quota": entry["quota"],
            "quota_source": entry["source"],
            "quota_checked": QUOTA_CHECKED,
        }
    return {
        "kind": "免费模型",
        "quota": DEFAULT_QUOTA,
        "quota_source": console,
        "quota_checked": QUOTA_CHECKED,
    }
