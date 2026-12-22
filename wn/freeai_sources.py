"""免费 AI API 清单的模型池接口地址。

渠道不在这里维护：当期有哪些免费渠道由 `wn/freeai_discover.py` 从 LiteLLM 价格表
自动推导，国内平台走该文件里的可追加清单。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 模型池接口

OPENROUTER_API = "https://openrouter.ai/api/v1"
OPENROUTER_MODELS = "https://openrouter.ai/api/v1/models"
MODELSCOPE_API = "https://api-inference.modelscope.cn/v1"
MODELSCOPE_MODELS = "https://api-inference.modelscope.cn/v1/models"
MODELSCOPE_MODEL_DETAIL = "https://modelscope.cn/api/v1/models/{model_id}"
VERCEL_MODELS = "https://ai-gateway.vercel.sh/v1/models"
KILO_MODELS = "https://api.kilocode.ai/api/openrouter/v1/models"
OPENCODE_MODELS = "https://opencode.ai/zen/v1/models"
AIRFORCE_MODELS = "https://api.airforce/v1/models"
POLLINATIONS_MODELS = "https://text.pollinations.ai/models"

CATALOG_DISCLAIMER = "额度、限速与条款随时调整，以各平台官网控制台为准。"
