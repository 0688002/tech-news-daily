# 免费 AI API 清单：13 个渠道、58 个免费模型

`2026-12-18`　·　免费渠道 13 家　·　免费模型 58 个　·　以官网为准

国内 5 家、海外 8 家免费 AI API 渠道，按免费方式列清免费模型与免费量；实时接口另有 OpenRouter 免费文本模型 15 个（近 7 天新增 2 个）、魔搭免费推理模型 43 个（近 7 天新增 1 个）。

- 免费渠道：13 家（国内 5 · 海外 8）
- 免费方式：3 类
- OpenRouter 免费模型：15 个（近 7 天新增 2）
- 魔搭免费推理模型：43 个（近 7 天新增 1）

## 免费渠道 · 国内（5 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| 智谱开放平台 | 免费模型 | GLM-4-Flash / GLM-4V-Flash 等 Flash 系列 | 免费模型按并发限速，不按 token 计费 | `https://open.bigmodel.cn/api/paas/v4` · [控制台](https://open.bigmodel.cn) |
| 百度千帆（文心） | 免费模型 | ERNIE-Speed / ERNIE-Lite 等轻量模型 | 轻量模型免费，旗舰模型按量计费 | `https://qianfan.baidubce.com/v2` · [控制台](https://console.bce.baidu.com/qianfan/) |
| 腾讯混元 | 免费模型 | hunyuan-lite 等轻量模型 | 轻量模型免费，高阶模型按量计费 | `https://api.hunyuan.cloud.tencent.com/v1` · [控制台](https://console.cloud.tencent.com/hunyuan) |
| 讯飞星火 | 免费模型 | Spark Lite | Lite 版免费，按并发限速 | `https://spark-api-open.xf-yun.com/v1` · [控制台](https://console.xfyun.cn) |
| 魔搭 ModelScope | 每日免费推理额度 | 社区托管模型（见下方实时清单） | 社区版推理 API 有每日调用次数上限，适合低频率验证 | `https://api-inference.modelscope.cn/v1` · [控制台](https://modelscope.cn)（需要绑定阿里云账号并实名） |

## 免费渠道 · 海外（8 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| OpenRouter | 免费模型池（:free 后缀） | 带 :free 后缀的模型 + openrouter/free 路由（见下方实时清单） | 免费模型池按账号余额限速，日调用上限随充值变化 | `https://openrouter.ai/api/v1` · [控制台](https://openrouter.ai/models?max_price=0)（免费额度可能被用于改进服务，别喂敏感数据） |
| Google AI Studio（Gemini API） | 免费层 | Gemini Flash / Flash-Lite 系列 | 免费层按 RPM / RPD 限速，额度随模型调整 | `https://generativelanguage.googleapis.com/v1beta/openai/` · [控制台](https://aistudio.google.com/apikey)（兼容 OpenAI 协议的端点） |
| Groq | 免费层 | Llama / Qwen / GPT-OSS 等开源模型 | 免费层按 RPM / RPD / TPM 限速 | `https://api.groq.com/openai/v1` · [控制台](https://console.groq.com/keys) |
| Mistral La Plateforme | 免费实验层 | Mistral 系列 + 部分开源模型 | 免费实验层限速，适合开发测试 | `https://api.mistral.ai/v1` · [控制台](https://console.mistral.ai) |
| Cerebras | 免费层 | Llama / Qwen 等高速推理模型 | 免费层按每分钟 token 数与日上限限速 | `https://api.cerebras.ai/v1` · [控制台](https://cloud.cerebras.ai) |
| GitHub Models | 每日免费请求 | OpenAI / Llama / Mistral 等模型集市 | 按模型给出每日免费请求数，用 GitHub 账号即可换 Token | `https://models.github.ai/inference` · [控制台](https://github.com/marketplace/models) |
| Cloudflare Workers AI | 每日免费额度 | 托管开源模型 + 图像/语音模型 | 每天赠送免费推理额度，超出按量计费 | `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1` · [控制台](https://dash.cloudflare.com)（需要替换 {account_id}） |
| Hugging Face Inference Providers | 每月免费额度 | 托管开源模型（路由到各家推理商） | 每月赠送额度，PRO 账号更高 | `https://router.huggingface.co/v1` · [控制台](https://huggingface.co/settings/tokens) |

## 免费模型（实时接口）

OpenRouter 共 472 个模型中筛出 15 个免费文本模型，魔搭免费推理 API 43 个，合计 58 个，按上架时间由新到旧排列。

- OpenRouter：`https://openrouter.ai/api/v1`
- 魔搭：`https://api-inference.modelscope.cn/v1`（实名注册即可调用）

> OpenRouter 相比上期新增 2 个：Google: Lyria 4、ScaleDown: Toolcall Fast (free)；魔搭新增 1 个：DeepSeek-V4.1-Flash-1017

| 模型 | 来源 | 上下文 | 上架 | 备注 |
| --- | --- | --- | --- | --- |
| [google/lyria-4](https://openrouter.ai/google/lyria-4) | OpenRouter | 1M | 2026-12-15 | 新增、text+audio->text+audio |
| [scaledown/toolcall-fast:free](https://openrouter.ai/scaledown/toolcall-fast:free) | OpenRouter | 100K | 2026-12-15 | 新增 |
| [deepseek-ai/DeepSeek-V4.1-Flash-1017](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1017) | 魔搭 | — | 2026-12-15 | 新增 |
| [XingChen-AGI/Xing4.0-29B-A4B](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-A4B) | 魔搭 | — | 2026-12-09 | — |
| [XingChen-AGI/Xing4.0-29B-Intent](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-Intent) | 魔搭 | — | 2026-12-09 | — |
| [Qwen/Qwen4-35B-A3B](https://modelscope.cn/models/Qwen/Qwen4-35B-A3B) | 魔搭 | — | 2026-12-04 | — |
| [recursive/flint-v1.1:free](https://openrouter.ai/recursive/flint-v1.1:free) | OpenRouter | 262K | 2026-12-02 | 开源权重 |
| [scaledown/toolcall:free](https://openrouter.ai/scaledown/toolcall:free) | OpenRouter | 1M | 2026-12-01 | — |
| [XingChen-AGI/Xing4.1-Preview](https://modelscope.cn/models/XingChen-AGI/Xing4.1-Preview) | 魔搭 | — | 2026-11-30 | — |
| [liquid/lfm-3-1.7b:free](https://openrouter.ai/liquid/lfm-3-1.7b:free) | OpenRouter | 262K | 2026-11-06 | 开源权重 |
| [deepseek-ai/DeepSeek-V4.1-Flash-1214](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1214) | 魔搭 | — | 2026-10-19 | — |
| [nvidia/nemotron-3.5-super-vl:free](https://openrouter.ai/nvidia/nemotron-3.5-super-vl:free) | OpenRouter | 1M | 2026-10-15 | 开源权重、text+image+video->text |
| [stepfun-ai/Step-5-Preview](https://modelscope.cn/models/stepfun-ai/Step-5-Preview) | 魔搭 | — | 2026-10-14 | — |
| [deepseek-ai/DeepSeek-V4.1-Flash](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash) | 魔搭 | — | 2026-09-14 | — |
| [nex-agi/Nex-N2.5-mini](https://modelscope.cn/models/nex-agi/Nex-N2.5-mini) | 魔搭 | — | 2026-09-11 | — |
| [nex-agi/Nex-N2.5-Pro](https://modelscope.cn/models/nex-agi/Nex-N2.5-Pro) | 魔搭 | — | 2026-09-11 | — |
| [Qwen/Qwen3.8-Flash-Next](https://modelscope.cn/models/Qwen/Qwen3.8-Flash-Next) | 魔搭 | — | 2026-08-26 | — |
| [early-access/EA-29B-A4B](https://modelscope.cn/models/early-access/EA-29B-A4B) | 魔搭 | — | 2026-08-21 | — |
| [Qwen/Qwen3.8-27B](https://modelscope.cn/models/Qwen/Qwen3.8-27B) | 魔搭 | — | 2026-08-19 | — |
| [z-ai/glm-5.3:free](https://openrouter.ai/z-ai/glm-5.3:free) | OpenRouter | 1M | 2026-08-18 | 开源权重 |
| [deepseek-ai/DeepSeek-V4-Pro-0813](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro-0813) | 魔搭 | — | 2026-08-18 | — |
| [nvidia/nemotron-3.5-lightning:free](https://openrouter.ai/nvidia/nemotron-3.5-lightning:free) | OpenRouter | 1M | 2026-08-11 | 开源权重 |
| [deepseek-ai/DeepSeek-V4-Flash-0731](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Flash-0731) | 魔搭 | — | 2026-08-03 | — |
| [moonshotai/Kimi-K3.1-Pro](https://modelscope.cn/models/moonshotai/Kimi-K3.1-Pro) | 魔搭 | — | 2026-07-28 | — |
| [deepseek-ai/DeepSeek-V4-Pro](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro) | 魔搭 | — | 2026-06-24 | — |
| [ZhipuAI/GLM-5.2](https://modelscope.cn/models/ZhipuAI/GLM-5.2) | 魔搭 | — | 2026-06-17 | — |
| [MiniMax/MiniMax-M3](https://modelscope.cn/models/MiniMax/MiniMax-M3) | 魔搭 | — | 2026-06-12 | — |
| [nvidia/nemotron-3-ultra-550b-a55b:free](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free) | OpenRouter | 1M | 2026-06-04 | 开源权重 |
| [stepfun-ai/Step-3.7-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.7-Flash) | 魔搭 | — | 2026-05-29 | — |
| [Shanghai_AI_Laboratory/Intern-S2-Preview](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S2-Preview) | 魔搭 | — | 2026-05-15 | — |
| [MedAIBase/AntAngelMed](https://modelscope.cn/models/MedAIBase/AntAngelMed) | 魔搭 | — | 2026-05-11 | — |
| [nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free](https://openrouter.ai/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free) | OpenRouter | 256K | 2026-04-28 | 开源权重、text+image+audio+video->text |
| [google/gemma-4-26b-a4b-it:free](https://openrouter.ai/google/gemma-4-26b-a4b-it:free) | OpenRouter | 262K | 2026-04-03 | 开源权重、text+image+video->text |
| [google/gemma-4-31b-it:free](https://openrouter.ai/google/gemma-4-31b-it:free) | OpenRouter | 262K | 2026-04-02 | 开源权重、text+image+video->text |
| [google/lyria-3-pro-preview](https://openrouter.ai/google/lyria-3-pro-preview) | OpenRouter | 1M | 2026-03-30 | text+image->text+audio |
| [google/lyria-3-clip-preview](https://openrouter.ai/google/lyria-3-clip-preview) | OpenRouter | 1M | 2026-03-30 | text+image->text+audio |
| [Qwen/Qwen3.5-122B-A10B](https://modelscope.cn/models/Qwen/Qwen3.5-122B-A10B) | 魔搭 | — | 2026-02-25 | — |
| [Qwen/Qwen3.5-27B](https://modelscope.cn/models/Qwen/Qwen3.5-27B) | 魔搭 | — | 2026-02-25 | — |
| [Qwen/Qwen3.5-35B-A3B](https://modelscope.cn/models/Qwen/Qwen3.5-35B-A3B) | 魔搭 | — | 2026-02-25 | — |
| [Qwen/Qwen3.5-397B-A17B](https://modelscope.cn/models/Qwen/Qwen3.5-397B-A17B) | 魔搭 | — | 2026-02-16 | — |
| [meituan-longcat/LongCat-Flash-Lite](https://modelscope.cn/models/meituan-longcat/LongCat-Flash-Lite) | 魔搭 | — | 2026-02-06 | — |
| [stepfun-ai/Step-3.5-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.5-Flash) | 魔搭 | — | 2026-02-04 | — |
| [openrouter/free](https://openrouter.ai/openrouter/free) | OpenRouter | 200K | 2026-02-01 | text+image->text |
| [ZhipuAI/GLM-4.7-Flash](https://modelscope.cn/models/ZhipuAI/GLM-4.7-Flash) | 魔搭 | — | 2026-01-19 | — |
| [MusePublic/Qwen-Image-Edit](https://modelscope.cn/models/MusePublic/Qwen-Image-Edit) | 魔搭 | — | 2025-10-10 | — |
| [Qwen/Qwen-Image-Edit](https://modelscope.cn/models/Qwen/Qwen-Image-Edit) | 魔搭 | — | 2025-10-10 | — |
| [OpenGVLab/InternVL3_5-241B-A28B](https://modelscope.cn/models/OpenGVLab/InternVL3_5-241B-A28B) | 魔搭 | — | 2025-09-29 | — |
| [Shanghai_AI_Laboratory/Intern-S1](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1) | 魔搭 | — | 2025-09-29 | — |
| [Shanghai_AI_Laboratory/Intern-S1-mini](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1-mini) | 魔搭 | — | 2025-09-29 | — |
| [MiniMax/MiniMax-M1-80k](https://modelscope.cn/models/MiniMax/MiniMax-M1-80k) | 魔搭 | — | 2025-06-29 | — |
| [PaddlePaddle/ERNIE-4.5-0.3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-0.3B-PT) | 魔搭 | — | 2025-06-29 | — |
| [PaddlePaddle/ERNIE-4.5-21B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-21B-A3B-PT) | 魔搭 | — | 2025-06-29 | — |
| [PaddlePaddle/ERNIE-4.5-300B-A47B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-300B-A47B-PT) | 魔搭 | — | 2025-06-29 | — |
| [PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT) | 魔搭 | — | 2025-06-29 | — |
| [opencompass/CompassJudger-1-32B-Instruct](https://modelscope.cn/models/opencompass/CompassJudger-1-32B-Instruct) | 魔搭 | — | 2024-12-05 | — |
| [XGenerationLab/XiYanSQL-QwenCoder-32B-2412](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2412) | 魔搭 | — | 2024-11-25 | — |
| [XGenerationLab/XiYanSQL-QwenCoder-32B-2504](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2504) | 魔搭 | — | 2024-11-25 | — |
| [mistralai/Mistral-Large-Instruct-2407](https://modelscope.cn/models/mistralai/Mistral-Large-Instruct-2407) | 魔搭 | — | 2024-06-30 | — |

## 免费方式速查

- **长期免费模型**（5 家）：国内：智谱开放平台、百度千帆（文心）、腾讯混元、讯飞星火；海外：OpenRouter
- **免费层（限速）**（4 家）：海外：Google AI Studio（Gemini API）、Groq、Mistral La Plateforme、Cerebras
- **周期免费额度**（4 家）：国内：魔搭 ModelScope；海外：GitHub Models、Cloudflare Workers AI、Hugging Face Inference Providers

*本期由程序抓取 OpenRouter / 魔搭公开接口，并合并人工维护的免费渠道清单生成；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 2026-12-18T13:56:19。*
