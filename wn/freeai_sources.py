"""免费 AI API 清单的数据：公开模型接口 + 人工维护的免费渠道清单。

额度与限制随时会变：清单只当索引用，每行都带官网入口，一切以官网控制台为准。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FreeTier:
    name: str
    region: str  # 国内 / 海外
    group: str  # 免费方式大类：长期免费模型 / 免费层（限速）/ 周期免费额度 / 新用户额度 / 体验金 / 本地部署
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
    "新用户额度 / 体验金",
    "本地部署",
)

OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
MODELSCOPE_MODELS = "https://api-inference.modelscope.cn/v1/models"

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
        "阿里云百炼（通义千问）", "国内", "周期免费额度", "新用户免费额度",
        "通义千问全系",
        "新用户每个模型有免费 token 额度，有效期约 180 天",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "https://bailian.console.aliyun.com",
        "兼容 OpenAI 协议，改 base_url 即可",
    ),
    FreeTier(
        "百度千帆（文心）", "国内", "长期免费模型", "免费模型",
        "ERNIE-Speed / ERNIE-Lite 等轻量模型",
        "轻量模型免费，旗舰模型按量计费",
        "https://qianfan.baidubce.com/v2",
        "https://console.bce.baidu.com/qianfan/",
    ),
    FreeTier(
        "火山方舟（豆包）", "国内", "周期免费额度", "新用户免费额度",
        "豆包系列模型",
        "新用户每个模型有免费 token 额度，可用于推理与 Agent",
        "https://ark.cn-beijing.volces.com/api/v3",
        "https://console.volcengine.com/ark",
        "需要先在控制台创建推理接入点",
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
        "硅基流动 SiliconFlow", "国内", "新用户额度 / 体验金", "注册体验金 + 部分模型免费",
        "部分开源模型（Qwen / DeepSeek 蒸馏版等）",
        "注册送体验金，部分小参数开源模型长期免费",
        "https://api.siliconflow.cn/v1",
        "https://cloud.siliconflow.cn",
    ),
    FreeTier(
        "魔搭 ModelScope", "国内", "周期免费额度", "每日免费推理额度",
        "社区托管模型（见下方实时清单）",
        "社区版推理 API 有每日调用次数上限，适合低频率验证",
        "https://api-inference.modelscope.cn/v1",
        "https://modelscope.cn",
        "需要绑定阿里云账号并实名",
    ),
    FreeTier(
        "MiniMax 开放平台", "国内", "新用户额度 / 体验金", "注册体验金",
        "abab / MiniMax 系列",
        "新用户注册赠送体验额度，之后按量计费",
        "https://api.minimax.chat/v1",
        "https://platform.minimaxi.com",
    ),
    FreeTier(
        "月之暗面 Kimi", "国内", "新用户额度 / 体验金", "注册体验金",
        "Kimi 系列",
        "开放平台新用户赠送额度，无长期免费模型",
        "https://api.moonshot.cn/v1",
        "https://platform.moonshot.cn",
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
        "Together AI", "海外", "新用户额度 / 体验金", "免费模型 + 试用金",
        "部分开源模型免费端点 + 新用户试用金",
        "免费端点限速，试用金按量消耗",
        "https://api.together.xyz/v1",
        "https://api.together.ai",
    ),
    FreeTier(
        "Hugging Face Inference Providers", "海外", "周期免费额度", "每月免费额度",
        "托管开源模型（路由到各家推理商）",
        "每月赠送额度，PRO 账号更高",
        "https://router.huggingface.co/v1",
        "https://huggingface.co/settings/tokens",
    ),
    FreeTier(
        "Cohere", "海外", "新用户额度 / 体验金", "免费试用 Key",
        "Command / Embed / Rerank 系列",
        "Trial Key 限速且仅限非商用评估",
        "https://api.cohere.com/v2",
        "https://dashboard.cohere.com/api-keys",
    ),
    FreeTier(
        "NVIDIA NIM", "海外", "新用户额度 / 体验金", "免费 API Credits",
        "NVIDIA 托管开源模型",
        "注册赠送 API credits，用完按量计费",
        "https://integrate.api.nvidia.com/v1",
        "https://build.nvidia.com",
    ),
    FreeTier(
        "Ollama（本地部署）", "海外", "本地部署", "本地运行，无 API 费用",
        "Llama / Qwen / Gemma 等开源模型",
        "跑在自己机器上，不产生 API 费用，只耗本地算力",
        "http://localhost:11434/v1",
        "https://ollama.com/download",
        "兼容 OpenAI 协议，适合离线/隐私场景",
    ),
)

CATALOG_DISCLAIMER = "额度、限速与条款随时调整，以各平台官网控制台为准。"
