# 免费 AI API 清单：22 个渠道、58 个免费模型

`2026-12-18`　·　免费渠道 22 家　·　免费模型 58 个　·　以官网为准

国内 10 家、海外 12 家免费 AI API 渠道，按免费方式列清免费模型与免费量；实时接口另有 OpenRouter 免费文本模型 15 个（近 7 天新增 2 个）、魔搭免费推理模型 43 个（近 7 天新增 1 个）。

- 免费渠道：22 家（国内 10 · 海外 12）
- 免费方式：5 类
- OpenRouter 免费模型：15 个（近 7 天新增 2）
- 魔搭免费推理模型：43 个（近 7 天新增 1）

## 免费渠道 · 国内（10 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| 智谱开放平台 | 免费模型 | GLM-4-Flash / GLM-4V-Flash 等 Flash 系列 | 免费模型按并发限速，不按 token 计费 | `https://open.bigmodel.cn/api/paas/v4` · [控制台](https://open.bigmodel.cn) |
| 阿里云百炼（通义千问） | 新用户免费额度 | 通义千问全系 | 新用户每个模型有免费 token 额度，有效期约 180 天 | `https://dashscope.aliyuncs.com/compatible-mode/v1` · [控制台](https://bailian.console.aliyun.com)（兼容 OpenAI 协议，改 base_url 即可） |
| 百度千帆（文心） | 免费模型 | ERNIE-Speed / ERNIE-Lite 等轻量模型 | 轻量模型免费，旗舰模型按量计费 | `https://qianfan.baidubce.com/v2` · [控制台](https://console.bce.baidu.com/qianfan/) |
| 火山方舟（豆包） | 新用户免费额度 | 豆包系列模型 | 新用户每个模型有免费 token 额度，可用于推理与 Agent | `https://ark.cn-beijing.volces.com/api/v3` · [控制台](https://console.volcengine.com/ark)（需要先在控制台创建推理接入点） |
| 腾讯混元 | 免费模型 | hunyuan-lite 等轻量模型 | 轻量模型免费，高阶模型按量计费 | `https://api.hunyuan.cloud.tencent.com/v1` · [控制台](https://console.cloud.tencent.com/hunyuan) |
| 讯飞星火 | 免费模型 | Spark Lite | Lite 版免费，按并发限速 | `https://spark-api-open.xf-yun.com/v1` · [控制台](https://console.xfyun.cn) |
| 硅基流动 SiliconFlow | 注册体验金 + 部分模型免费 | 部分开源模型（Qwen / DeepSeek 蒸馏版等） | 注册送体验金，部分小参数开源模型长期免费 | `https://api.siliconflow.cn/v1` · [控制台](https://cloud.siliconflow.cn) |
| 魔搭 ModelScope | 每日免费推理额度 | 社区托管模型（见下方实时清单） | 社区版推理 API 有每日调用次数上限，适合低频率验证 | `https://api-inference.modelscope.cn/v1` · [控制台](https://modelscope.cn)（需要绑定阿里云账号并实名） |
| MiniMax 开放平台 | 注册体验金 | abab / MiniMax 系列 | 新用户注册赠送体验额度，之后按量计费 | `https://api.minimax.chat/v1` · [控制台](https://platform.minimaxi.com) |
| 月之暗面 Kimi | 注册体验金 | Kimi 系列 | 开放平台新用户赠送额度，无长期免费模型 | `https://api.moonshot.cn/v1` · [控制台](https://platform.moonshot.cn) |

## 免费渠道 · 海外（12 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| OpenRouter | 免费模型池（:free 后缀） | 带 :free 后缀的模型 + openrouter/free 路由（见下方实时清单） | 免费模型池按账号余额限速，日调用上限随充值变化 | `https://openrouter.ai/api/v1` · [控制台](https://openrouter.ai/models?max_price=0)（免费额度可能被用于改进服务，别喂敏感数据） |
| Google AI Studio（Gemini API） | 免费层 | Gemini Flash / Flash-Lite 系列 | 免费层按 RPM / RPD 限速，额度随模型调整 | `https://generativelanguage.googleapis.com/v1beta/openai/` · [控制台](https://aistudio.google.com/apikey)（兼容 OpenAI 协议的端点） |
| Groq | 免费层 | Llama / Qwen / GPT-OSS 等开源模型 | 免费层按 RPM / RPD / TPM 限速 | `https://api.groq.com/openai/v1` · [控制台](https://console.groq.com/keys) |
| Mistral La Plateforme | 免费实验层 | Mistral 系列 + 部分开源模型 | 免费实验层限速，适合开发测试 | `https://api.mistral.ai/v1` · [控制台](https://console.mistral.ai) |
| Cerebras | 免费层 | Llama / Qwen 等高速推理模型 | 免费层按每分钟 token 数与日上限限速 | `https://api.cerebras.ai/v1` · [控制台](https://cloud.cerebras.ai) |
| GitHub Models | 每日免费请求 | OpenAI / Llama / Mistral 等模型集市 | 按模型给出每日免费请求数，用 GitHub 账号即可换 Token | `https://models.github.ai/inference` · [控制台](https://github.com/marketplace/models) |
| Cloudflare Workers AI | 每日免费额度 | 托管开源模型 + 图像/语音模型 | 每天赠送免费推理额度，超出按量计费 | `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1` · [控制台](https://dash.cloudflare.com)（需要替换 {account_id}） |
| Together AI | 免费模型 + 试用金 | 部分开源模型免费端点 + 新用户试用金 | 免费端点限速，试用金按量消耗 | `https://api.together.xyz/v1` · [控制台](https://api.together.ai) |
| Hugging Face Inference Providers | 每月免费额度 | 托管开源模型（路由到各家推理商） | 每月赠送额度，PRO 账号更高 | `https://router.huggingface.co/v1` · [控制台](https://huggingface.co/settings/tokens) |
| Cohere | 免费试用 Key | Command / Embed / Rerank 系列 | Trial Key 限速且仅限非商用评估 | `https://api.cohere.com/v2` · [控制台](https://dashboard.cohere.com/api-keys) |
| NVIDIA NIM | 免费 API Credits | NVIDIA 托管开源模型 | 注册赠送 API credits，用完按量计费 | `https://integrate.api.nvidia.com/v1` · [控制台](https://build.nvidia.com) |
| Ollama（本地部署） | 本地运行，无 API 费用 | Llama / Qwen / Gemma 等开源模型 | 跑在自己机器上，不产生 API 费用，只耗本地算力 | `http://localhost:11434/v1` · [控制台](https://ollama.com/download)（兼容 OpenAI 协议，适合离线/隐私场景） |

## 免费模型（实时接口）

### OpenRouter · 免费文本模型（15 个，近 7 天新增 2 个）

共 472 个模型中筛出 15 个输入输出都免费的文本模型。

| 模型 ID | 上下文 | 上架 | 备注 |
| --- | --- | --- | --- |
| [google/lyria-4](https://openrouter.ai/google/lyria-4) | 1M | 2026-12-15 | 新增、text+audio->text+audio |
| [scaledown/toolcall-fast:free](https://openrouter.ai/scaledown/toolcall-fast:free) | 100K | 2026-12-15 | 新增 |
| [recursive/flint-v1.1:free](https://openrouter.ai/recursive/flint-v1.1:free) | 262K | 2026-12-02 | 开源权重 |
| [scaledown/toolcall:free](https://openrouter.ai/scaledown/toolcall:free) | 1M | 2026-12-01 | — |
| [liquid/lfm-3-1.7b:free](https://openrouter.ai/liquid/lfm-3-1.7b:free) | 262K | 2026-11-06 | 开源权重 |
| [nvidia/nemotron-3.5-super-vl:free](https://openrouter.ai/nvidia/nemotron-3.5-super-vl:free) | 1M | 2026-10-15 | 开源权重、text+image+video->text |
| [z-ai/glm-5.3:free](https://openrouter.ai/z-ai/glm-5.3:free) | 1M | 2026-08-18 | 开源权重 |
| [nvidia/nemotron-3.5-lightning:free](https://openrouter.ai/nvidia/nemotron-3.5-lightning:free) | 1M | 2026-08-11 | 开源权重 |
| [nvidia/nemotron-3-ultra-550b-a55b:free](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free) | 1M | 2026-06-04 | 开源权重 |
| [nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free](https://openrouter.ai/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free) | 256K | 2026-04-28 | 开源权重、text+image+audio+video->text |
| [google/gemma-4-26b-a4b-it:free](https://openrouter.ai/google/gemma-4-26b-a4b-it:free) | 262K | 2026-04-03 | 开源权重、text+image+video->text |
| [google/gemma-4-31b-it:free](https://openrouter.ai/google/gemma-4-31b-it:free) | 262K | 2026-04-02 | 开源权重、text+image+video->text |
| [google/lyria-3-pro-preview](https://openrouter.ai/google/lyria-3-pro-preview) | 1M | 2026-03-30 | text+image->text+audio |
| [google/lyria-3-clip-preview](https://openrouter.ai/google/lyria-3-clip-preview) | 1M | 2026-03-30 | text+image->text+audio |
| [openrouter/free](https://openrouter.ai/openrouter/free) | 200K | 2026-02-01 | text+image->text |

### 魔搭 ModelScope · 国内免费推理 API（43 个，近 7 天新增 1 个）

`https://api-inference.modelscope.cn/v1`　实名注册后即可调用。

新增：[deepseek-ai/DeepSeek-V4.1-Flash-1017](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1017)

全部：**[deepseek-ai/DeepSeek-V4.1-Flash-1017](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1017)**、[XingChen-AGI/Xing4.0-29B-A4B](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-A4B)、[XingChen-AGI/Xing4.0-29B-Intent](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-Intent)、[Qwen/Qwen4-35B-A3B](https://modelscope.cn/models/Qwen/Qwen4-35B-A3B)、[XingChen-AGI/Xing4.1-Preview](https://modelscope.cn/models/XingChen-AGI/Xing4.1-Preview)、[deepseek-ai/DeepSeek-V4.1-Flash-1214](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1214)、[stepfun-ai/Step-5-Preview](https://modelscope.cn/models/stepfun-ai/Step-5-Preview)、[deepseek-ai/DeepSeek-V4.1-Flash](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash)、[nex-agi/Nex-N2.5-mini](https://modelscope.cn/models/nex-agi/Nex-N2.5-mini)、[nex-agi/Nex-N2.5-Pro](https://modelscope.cn/models/nex-agi/Nex-N2.5-Pro)、[Qwen/Qwen3.8-Flash-Next](https://modelscope.cn/models/Qwen/Qwen3.8-Flash-Next)、[early-access/EA-29B-A4B](https://modelscope.cn/models/early-access/EA-29B-A4B)、[Qwen/Qwen3.8-27B](https://modelscope.cn/models/Qwen/Qwen3.8-27B)、[deepseek-ai/DeepSeek-V4-Pro-0813](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro-0813)、[deepseek-ai/DeepSeek-V4-Flash-0731](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Flash-0731)、[moonshotai/Kimi-K3.1-Pro](https://modelscope.cn/models/moonshotai/Kimi-K3.1-Pro)、[deepseek-ai/DeepSeek-V4-Pro](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro)、[ZhipuAI/GLM-5.2](https://modelscope.cn/models/ZhipuAI/GLM-5.2)、[MiniMax/MiniMax-M3](https://modelscope.cn/models/MiniMax/MiniMax-M3)、[stepfun-ai/Step-3.7-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.7-Flash)、[Shanghai_AI_Laboratory/Intern-S2-Preview](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S2-Preview)、[MedAIBase/AntAngelMed](https://modelscope.cn/models/MedAIBase/AntAngelMed)、[Qwen/Qwen3.5-122B-A10B](https://modelscope.cn/models/Qwen/Qwen3.5-122B-A10B)、[Qwen/Qwen3.5-27B](https://modelscope.cn/models/Qwen/Qwen3.5-27B)、[Qwen/Qwen3.5-35B-A3B](https://modelscope.cn/models/Qwen/Qwen3.5-35B-A3B)、[Qwen/Qwen3.5-397B-A17B](https://modelscope.cn/models/Qwen/Qwen3.5-397B-A17B)、[meituan-longcat/LongCat-Flash-Lite](https://modelscope.cn/models/meituan-longcat/LongCat-Flash-Lite)、[stepfun-ai/Step-3.5-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.5-Flash)、[ZhipuAI/GLM-4.7-Flash](https://modelscope.cn/models/ZhipuAI/GLM-4.7-Flash)、[MusePublic/Qwen-Image-Edit](https://modelscope.cn/models/MusePublic/Qwen-Image-Edit)、[Qwen/Qwen-Image-Edit](https://modelscope.cn/models/Qwen/Qwen-Image-Edit)、[OpenGVLab/InternVL3_5-241B-A28B](https://modelscope.cn/models/OpenGVLab/InternVL3_5-241B-A28B)、[Shanghai_AI_Laboratory/Intern-S1](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1)、[Shanghai_AI_Laboratory/Intern-S1-mini](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1-mini)、[MiniMax/MiniMax-M1-80k](https://modelscope.cn/models/MiniMax/MiniMax-M1-80k)、[PaddlePaddle/ERNIE-4.5-0.3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-0.3B-PT)、[PaddlePaddle/ERNIE-4.5-21B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-21B-A3B-PT)、[PaddlePaddle/ERNIE-4.5-300B-A47B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-300B-A47B-PT)、[PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT)、[opencompass/CompassJudger-1-32B-Instruct](https://modelscope.cn/models/opencompass/CompassJudger-1-32B-Instruct)、[XGenerationLab/XiYanSQL-QwenCoder-32B-2412](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2412)、[XGenerationLab/XiYanSQL-QwenCoder-32B-2504](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2504)、[mistralai/Mistral-Large-Instruct-2407](https://modelscope.cn/models/mistralai/Mistral-Large-Instruct-2407)

## 免费方式速查

- **长期免费模型**（5 家）：国内：智谱开放平台、百度千帆（文心）、腾讯混元、讯飞星火；海外：OpenRouter
- **免费层（限速）**（4 家）：海外：Google AI Studio（Gemini API）、Groq、Mistral La Plateforme、Cerebras
- **周期免费额度**（6 家）：国内：阿里云百炼（通义千问）、火山方舟（豆包）、魔搭 ModelScope；海外：GitHub Models、Cloudflare Workers AI、Hugging Face Inference Providers
- **新用户额度 / 体验金**（6 家）：国内：硅基流动 SiliconFlow、MiniMax 开放平台、月之暗面 Kimi；海外：Together AI、Cohere、NVIDIA NIM
- **本地部署**（1 家）：海外：Ollama（本地部署）

*本期由程序抓取 OpenRouter / 魔搭公开接口，并合并人工维护的免费渠道清单生成；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 2026-12-18T13:45:11。*
