![免费 AI API 清单：18 个渠道、63 个免费模型](ai-cover.png)

# 免费 AI API 清单：18 个渠道、63 个免费模型

`2026-12-21`　·　免费渠道 18 家　·　免费模型 63 个　·　以官网为准

## 免费渠道 · 国内（5 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| 智谱开放平台 | 免费模型 | GLM-4-Flash / GLM-4V-Flash 等 Flash 系列 | 免费模型按并发限速，不按 token 计费 | `https://open.bigmodel.cn/api/paas/v4` · [控制台](https://open.bigmodel.cn) |
| 百度千帆（文心） | 免费模型 | ERNIE-Speed / ERNIE-Lite 等轻量模型 | 轻量模型免费，旗舰模型按量计费 | `https://qianfan.baidubce.com/v2` · [控制台](https://console.bce.baidu.com/qianfan/) |
| 腾讯混元 | 免费模型 | hunyuan-lite 等轻量模型 | 轻量模型免费，高阶模型按量计费 | `https://api.hunyuan.cloud.tencent.com/v1` · [控制台](https://console.cloud.tencent.com/hunyuan) |
| 讯飞星火 | 免费模型 | Spark Lite | Lite 版免费，按并发限速 | `https://spark-api-open.xf-yun.com/v1` · [控制台](https://console.xfyun.cn) |
| 魔搭 ModelScope | 每日免费推理额度 | 社区托管模型（见下方实时清单） | 社区版推理 API 有每日调用次数上限，适合低频率验证 | `https://api-inference.modelscope.cn/v1` · [控制台](https://modelscope.cn)（需要绑定阿里云账号并实名） |

## 免费渠道 · 海外（13 家）

| 平台 | 免费方式 | 免费模型 | 免费量 | API / 入口 |
| --- | --- | --- | --- | --- |
| OpenRouter | 免费模型池（:free 后缀） | 带 :free 后缀的模型 + openrouter/free 路由（见下方实时清单） | 免费模型池按账号余额限速，日调用上限随充值变化 | `https://openrouter.ai/api/v1` · [控制台](https://openrouter.ai/models?max_price=0)（免费额度可能被用于改进服务，别喂敏感数据） |
| OpenCode Zen | 免费模型（-free 后缀） | Big Pickle / DeepSeek-V4.1-Flash / Nemotron-3.5 等（见下方实时清单） | 带 -free 后缀的模型免费但限速，其他模型按量计费 | `https://opencode.ai/zen/v1` · [控制台](https://opencode.ai/zen)（OpenCode 聚合网关，部分 stealth 模型限时免费） |
| Vercel AI Gateway | 0 价模型 | Nemotron-3.5-Lightning / Flint / SubQ 等 0 价模型（见下方实时清单） | 输入输出标价均为 $0 的模型免费调用，其余按量；需 Vercel 账号 | `https://ai-gateway.vercel.sh/v1` · [控制台](https://vercel.com/ai-gateway) |
| Kilo Code Gateway | isFree 免费模型 | Upstage Solar Mini / Nemotron / GLM-5.3 等（见下方实时清单） | 标记 isFree 的模型免费但限速，其他按量计费 | `https://api.kilocode.ai/api/openrouter/v1` · [控制台](https://kilocode.ai)（社区聚合网关，免费模型列表与 OpenRouter 有不少重合） |
| AirForce | free 档模型 | Mistral Large / Codestral / Ministral 等 Mistral 系列 | free 档限速免费，其余模型按量计费 | `https://api.airforce/v1` · [控制台](https://api.airforce)（社区聚合网关，free 档以 Mistral 系为主） |
| Pollinations | 匿名免费模型 | openai-fast（GPT-6 Luna） | 匿名档免注册但限速，适合测试 | `https://text.pollinations.ai/openai` · [控制台](https://pollinations.ai)（社区免费代理，稳定性有限） |
| Google AI Studio（Gemini API） | 免费层 | Gemini Flash / Flash-Lite 系列 | 免费层按 RPM / RPD 限速，额度随模型调整 | `https://generativelanguage.googleapis.com/v1beta/openai/` · [控制台](https://aistudio.google.com/apikey)（兼容 OpenAI 协议的端点） |
| Groq | 免费层 | Llama / Qwen / GPT-OSS 等开源模型 | 免费层按 RPM / RPD / TPM 限速 | `https://api.groq.com/openai/v1` · [控制台](https://console.groq.com/keys) |
| Mistral La Plateforme | 免费实验层 | Mistral 系列 + 部分开源模型 | 免费实验层限速，适合开发测试 | `https://api.mistral.ai/v1` · [控制台](https://console.mistral.ai) |
| Cerebras | 免费层 | Llama / Qwen 等高速推理模型 | 免费层按每分钟 token 数与日上限限速 | `https://api.cerebras.ai/v1` · [控制台](https://cloud.cerebras.ai) |
| GitHub Models | 每日免费请求 | OpenAI / Llama / Mistral 等模型集市 | 按模型给出每日免费请求数，用 GitHub 账号即可换 Token | `https://models.github.ai/inference` · [控制台](https://github.com/marketplace/models) |
| Cloudflare Workers AI | 每日免费额度 | 托管开源模型 + 图像/语音模型 | 每天赠送免费推理额度，超出按量计费 | `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1` · [控制台](https://dash.cloudflare.com)（需要替换 {account_id}） |
| Hugging Face Inference Providers | 每月免费额度 | 托管开源模型（路由到各家推理商） | 每月赠送额度，PRO 账号更高 | `https://router.huggingface.co/v1` · [控制台](https://huggingface.co/settings/tokens) |

## 免费模型（按上架时间排序）

> 相比上期新增 3 个：Prime Intellect: INTELLECT-4 (free)、ScaleDown: Toolcall Fast (free)、DeepSeek-V4.1-Flash-1214；下架 / 转收费 8 个：Mistral: ministral-14b-2512、Mistral: ministral-3b-2512、Mistral: ministral-8b-2512、Mistral: mistral-large-2512、Mistral: codestral-2508、Mistral: voxtral-small-2507、Mistral: mistral-tiny-2407、Mistral: open-mistral-nemo-2407

| 模型 | 上架 | 来源 | 上下文 | 备注 |
| --- | --- | --- | --- | --- |
| [prime-intellect/intellect-4:free](https://openrouter.ai/prime-intellect/intellect-4:free) | 2026-12-19 | OpenRouter / Kilo | 1M | 新增、开源权重、推理 |
| [scaledown/toolcall-fast:free](https://openrouter.ai/scaledown/toolcall-fast:free) | 2026-12-15 | OpenRouter / Kilo | 100K | 新增 |
| [deepseek-ai/DeepSeek-V4.1-Flash-1214](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1214) | 2026-12-14 | 魔搭 | — | 新增 |
| [muse-ember-1.1-free](https://opencode.ai/zen) | 2026-12-08 | OpenCode | 1M | 推理 |
| [subq-savant-1.4-free](https://opencode.ai/zen) | 2026-12-04 | OpenCode | 4.2M | 推理 |
| [Qwen/Qwen4-35B-A3B](https://modelscope.cn/models/Qwen/Qwen4-35B-A3B) | 2026-12-03 | 魔搭 | — | — |
| [recursive/flint-v1.1:free](https://openrouter.ai/recursive/flint-v1.1:free) | 2026-12-02 | OpenRouter / Vercel / Kilo / OpenCode | 262K | 开源权重、推理 |
| [reflection/beam-contributor](https://vercel.com/ai-gateway/models/reflection/beam-contributor) | 2026-12-01 | Vercel | 1M | 开源权重、推理 |
| [scaledown/toolcall:free](https://openrouter.ai/scaledown/toolcall:free) | 2026-12-01 | OpenRouter / Vercel / Kilo | 1M | — |
| [XingChen-AGI/Xing4.1-Preview](https://modelscope.cn/models/XingChen-AGI/Xing4.1-Preview) | 2026-11-22 | 魔搭 | — | — |

其余 53 个见 ai.json。
