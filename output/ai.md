# 免费 AI API 清单：18 个渠道、71 个免费模型

`2026-12-18`　·　免费渠道 18 家　·　免费模型 71 个　·　最新动态 30 条　·　以官网为准

国内 5 家、海外 13 家免费 AI API 渠道，按免费方式列清免费模型与免费量；实时接口从 7 个聚合网关 / 社区代理筛出并去重合并 71 个免费文本模型（近 7 天新增 4 个），按能力强度估算由高到低排列；另有近 72 小时 30 条免费 / 新模型 / 调价动态。全部规则抓取，不调用模型。

- 免费渠道：18 家（国内 5 · 海外 13）
- 免费模型：71 个（合并自 7 个实时接口，近 7 天新增 4）
- 最新动态：30 条（近 72 小时，10 个消息源有命中）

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

## 免费模型（实时接口 · 按强度估算排序）

从 7 个公开模型接口共 2341 个模型中筛出 88 条免费记录，按模型名去重合并为 71 个免费文本模型，按强度估算分由高到低排列（近 7 天新增 4 个）。

- 接口：`https://openrouter.ai/api/v1`、`https://api-inference.modelscope.cn/v1`、`https://ai-gateway.vercel.sh/v1`、`https://api.kilocode.ai/api/openrouter/v1`、`https://opencode.ai/zen/v1`、`https://api.airforce/v1`、`https://text.pollinations.ai/openai`
- 各来源免费模型：OpenRouter 11 / 魔搭 41 / Vercel 7 / Kilo 10 / OpenCode 10 / AirForce 8 / Pollinations 1
- 强度分：参数规模 + 版本代次 + Pro/Flash 等档位 + 上下文的启发式估算，仅用于排序，不代表官方评测结论。

> 相比上期新增 4 个：DeepSeek-V4.1-Flash、DeepSeek-V4.1-Flash-1017、Arrow 2.5、ScaleDown: Toolcall Fast (free)

| 模型 | 强度 | 来源 | 上下文 | 上架 | 备注 |
| --- | --- | --- | --- | --- | --- |
| [deepseek-ai/DeepSeek-V4-Pro-0813](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro-0813) | 97 | 魔搭 | — | 2026-08-18 | — |
| [deepseek-ai/DeepSeek-V4-Pro](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Pro) | 96 | 魔搭 | — | 2026-06-24 | — |
| [moonshotai/Kimi-K3.1-Pro](https://modelscope.cn/models/moonshotai/Kimi-K3.1-Pro) | 95 | 魔搭 | — | 2026-07-28 | — |
| [Qwen/Qwen3.5-397B-A17B](https://modelscope.cn/models/Qwen/Qwen3.5-397B-A17B) | 94 | 魔搭 | — | 2026-02-16 | — |
| [z-ai/glm-5.3:free](https://openrouter.ai/z-ai/glm-5.3:free) | 93 | OpenRouter / Kilo | 1M | 2026-08-18 | 开源权重、推理 |
| [Qwen/Qwen4-35B-A3B](https://modelscope.cn/models/Qwen/Qwen4-35B-A3B) | 92 | 魔搭 | — | 2026-12-04 | — |
| [nvidia/nemotron-3-ultra-550b-a55b:free](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free) | 91 | OpenRouter / Kilo | 1M | 2026-06-04 | 开源权重、推理 |
| [MiniMax/MiniMax-M3](https://modelscope.cn/models/MiniMax/MiniMax-M3) | 90 | 魔搭 | — | 2026-06-12 | — |
| [deepseek-ai/DeepSeek-V4.1-Flash-1214](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1214) | 90 | 魔搭 | — | 2026-10-19 | — |
| [deepseek-ai/DeepSeek-V4.1-Flash](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash) | 90 | 魔搭 / OpenCode | 200K | 2026-12-14 | 新增、开源权重、推理 |
| [deepseek-ai/DeepSeek-V4.1-Flash-1017](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1017) | 90 | 魔搭 | — | 2026-12-15 | 新增 |
| [ZhipuAI/GLM-5.2](https://modelscope.cn/models/ZhipuAI/GLM-5.2) | 89 | 魔搭 | — | 2026-06-17 | — |
| [nvidia/nemotron-3.5-super-vl:free](https://openrouter.ai/nvidia/nemotron-3.5-super-vl:free) | 88 | OpenRouter / Kilo / OpenCode | 1M | 2026-10-15 | 开源权重、推理、text+image+video->text |
| [stepfun-ai/Step-5-Preview](https://modelscope.cn/models/stepfun-ai/Step-5-Preview) | 87 | 魔搭 | — | 2026-10-14 | — |
| [Qwen/Qwen3.5-122B-A10B](https://modelscope.cn/models/Qwen/Qwen3.5-122B-A10B) | 86 | 魔搭 | — | 2026-02-25 | — |
| [muse-ember-1.1-free](https://opencode.ai/zen) | 86 | OpenCode | 1M | 2026-12-08 | 推理 |
| [deepseek-ai/DeepSeek-V4-Flash-0731](https://modelscope.cn/models/deepseek-ai/DeepSeek-V4-Flash-0731) | 85 | 魔搭 | — | 2026-08-03 | — |
| [XingChen-AGI/Xing4.1-Preview](https://modelscope.cn/models/XingChen-AGI/Xing4.1-Preview) | 85 | 魔搭 | — | 2026-11-30 | — |
| [big-pickle](https://opencode.ai/zen) | 84 | OpenCode | 200K | 2025-10-17 | 推理 |
| [subquadratic/subq-savant-1.4](https://vercel.com/ai-gateway/models/subquadratic/subq-savant-1.4) | 84 | Vercel / OpenCode | 4.2M | 2026-12-04 | 推理 |
| [nex-agi/Nex-N2.5-Pro](https://modelscope.cn/models/nex-agi/Nex-N2.5-Pro) | 82 | 魔搭 | — | 2026-09-11 | — |
| [stealth/glyph-cluster](https://vercel.com/ai-gateway/models/stealth/glyph-cluster) | 82 | Vercel / Kilo | 256K | 2026-10-07 | 推理 |
| [Shanghai_AI_Laboratory/Intern-S2-Preview](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S2-Preview) | 81 | 魔搭 | — | 2026-05-15 | — |
| [iceman-free](https://opencode.ai/zen) | 80 | OpenCode | 262K | 2026-11-06 | 推理 |
| [hy4-flash-free](https://opencode.ai/zen) | 80 | OpenCode | 1M | 2026-11-16 | 开源权重、推理 |
| [openai-fast](https://pollinations.ai) | 79 | Pollinations | — |  | 推理 |
| [nvidia/nemotron-3.5-lightning:free](https://openrouter.ai/nvidia/nemotron-3.5-lightning:free) | 79 | OpenRouter / Vercel / Kilo / OpenCode | 1M | 2026-10-14 | 开源权重、推理 |
| [google/gemma-4-31b-it:free](https://openrouter.ai/google/gemma-4-31b-it:free) | 78 | OpenRouter | 262K | 2026-04-02 | 开源权重、推理、text+image+video->text |
| [Qwen/Qwen3.8-27B](https://modelscope.cn/models/Qwen/Qwen3.8-27B) | 78 | 魔搭 | — | 2026-08-19 | — |
| [recursive/flint-v1.1:free](https://openrouter.ai/recursive/flint-v1.1:free) | 77 | OpenRouter / Vercel / Kilo / OpenCode | 262K | 2026-12-02 | 开源权重、推理 |
| [quiverai/arrow-2.5](https://vercel.com/ai-gateway/models/quiverai/arrow-2.5) | 77 | Vercel | 131K | 2026-12-15 | 新增、推理 |
| [PaddlePaddle/ERNIE-4.5-300B-A47B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-300B-A47B-PT) | 76 | 魔搭 | — | 2025-06-29 | — |
| [google/gemma-4-26b-a4b-it:free](https://openrouter.ai/google/gemma-4-26b-a4b-it:free) | 76 | OpenRouter | 262K | 2026-04-03 | 开源权重、推理、text+image+video->text |
| [stepfun-ai/Step-3.7-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.7-Flash) | 76 | 魔搭 | — | 2026-05-29 | — |
| [Shanghai_AI_Laboratory/Intern-S1](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1) | 75 | 魔搭 | — | 2025-09-29 | — |
| [mistralai/Mistral-Large-Instruct-2407](https://modelscope.cn/models/mistralai/Mistral-Large-Instruct-2407) | 74 | 魔搭 | — | 2024-06-30 | — |
| [mistral-large-2512](https://api.airforce) | 74 | AirForce | — | 2025-12-01 | — |
| [reflection/beam-contributor](https://vercel.com/ai-gateway/models/reflection/beam-contributor) | 74 | Vercel | 1M | 2026-12-01 | 开源权重、推理 |
| [OpenGVLab/InternVL3_5-241B-A28B](https://modelscope.cn/models/OpenGVLab/InternVL3_5-241B-A28B) | 73 | 魔搭 | — | 2025-09-29 | — |
| [Qwen/Qwen3.5-27B](https://modelscope.cn/models/Qwen/Qwen3.5-27B) | 73 | 魔搭 | — | 2026-02-25 | — |
| [mimo-v2.6-flash-free](https://opencode.ai/zen) | 73 | OpenCode | 200K | 2026-09-22 | 开源权重、推理 |
| [MedAIBase/AntAngelMed](https://modelscope.cn/models/MedAIBase/AntAngelMed) | 72 | 魔搭 | — | 2026-05-11 | — |
| [Qwen/Qwen3.8-Flash-Next](https://modelscope.cn/models/Qwen/Qwen3.8-Flash-Next) | 72 | 魔搭 | — | 2026-08-26 | — |
| [scaledown/toolcall:free](https://openrouter.ai/scaledown/toolcall:free) | 72 | OpenRouter / Vercel / Kilo | 1M | 2026-12-01 | — |
| [scaledown/toolcall-fast:free](https://openrouter.ai/scaledown/toolcall-fast:free) | 72 | OpenRouter / Kilo | 100K | 2026-12-15 | 新增 |
| [nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free](https://openrouter.ai/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free) | 69 | OpenRouter / Kilo | 256K | 2026-04-28 | 开源权重、推理、text+image+audio+video->text |
| [XingChen-AGI/Xing4.0-29B-A4B](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-A4B) | 69 | 魔搭 | — | 2026-12-09 | — |
| [XingChen-AGI/Xing4.0-29B-Intent](https://modelscope.cn/models/XingChen-AGI/Xing4.0-29B-Intent) | 69 | 魔搭 | — | 2026-12-09 | — |
| [Qwen/Qwen3.5-35B-A3B](https://modelscope.cn/models/Qwen/Qwen3.5-35B-A3B) | 68 | 魔搭 | — | 2026-02-25 | — |
| [MiniMax/MiniMax-M1-80k](https://modelscope.cn/models/MiniMax/MiniMax-M1-80k) | 66 | 魔搭 | — | 2025-06-29 | — |
| [meituan-longcat/LongCat-Flash-Lite](https://modelscope.cn/models/meituan-longcat/LongCat-Flash-Lite) | 66 | 魔搭 | — | 2026-02-06 | — |
| [codestral-2508](https://api.airforce) | 65 | AirForce | — | 2025-08-01 | — |
| [stepfun-ai/Step-3.5-Flash](https://modelscope.cn/models/stepfun-ai/Step-3.5-Flash) | 65 | 魔搭 | — | 2026-02-04 | — |
| [PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-VL-28B-A3B-PT) | 63 | 魔搭 | — | 2025-06-29 | — |
| [ZhipuAI/GLM-4.7-Flash](https://modelscope.cn/models/ZhipuAI/GLM-4.7-Flash) | 63 | 魔搭 | — | 2026-01-19 | — |
| [upstage/solar-mini-4-5-free](https://kilocode.ai/models/upstage/solar-mini-4-5-free) | 62 | Kilo | 524K | 2025-08-26 | 推理 |
| [opencompass/CompassJudger-1-32B-Instruct](https://modelscope.cn/models/opencompass/CompassJudger-1-32B-Instruct) | 61 | 魔搭 | — | 2024-12-05 | — |
| [XGenerationLab/XiYanSQL-QwenCoder-32B-2412](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2412) | 60 | 魔搭 | — | 2024-11-25 | — |
| [XGenerationLab/XiYanSQL-QwenCoder-32B-2504](https://modelscope.cn/models/XGenerationLab/XiYanSQL-QwenCoder-32B-2504) | 60 | 魔搭 | — | 2024-11-25 | — |
| [PaddlePaddle/ERNIE-4.5-21B-A3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-21B-A3B-PT) | 60 | 魔搭 | — | 2025-06-29 | — |
| [early-access/EA-29B-A4B](https://modelscope.cn/models/early-access/EA-29B-A4B) | 59 | 魔搭 | — | 2026-08-21 | — |
| [Shanghai_AI_Laboratory/Intern-S1-mini](https://modelscope.cn/models/Shanghai_AI_Laboratory/Intern-S1-mini) | 58 | 魔搭 | — | 2025-09-29 | — |
| [ministral-14b-2512](https://api.airforce) | 58 | AirForce | — | 2025-12-01 | — |
| [nex-agi/Nex-N2.5-mini](https://modelscope.cn/models/nex-agi/Nex-N2.5-mini) | 58 | 魔搭 | — | 2026-09-11 | — |
| [ministral-8b-2512](https://api.airforce) | 54 | AirForce | — | 2025-12-01 | — |
| [open-mistral-nemo-2407](https://api.airforce) | 52 | AirForce | — | 2024-07-01 | — |
| [voxtral-small-2507](https://api.airforce) | 52 | AirForce | — | 2025-07-01 | — |
| [ministral-3b-2512](https://api.airforce) | 46 | AirForce | — | 2025-12-01 | — |
| [mistral-tiny-2407](https://api.airforce) | 42 | AirForce | — | 2024-07-01 | — |
| [liquid/lfm-3-1.7b:free](https://openrouter.ai/liquid/lfm-3-1.7b:free) | 39 | OpenRouter | 262K | 2026-11-06 | 开源权重、推理 |
| [PaddlePaddle/ERNIE-4.5-0.3B-PT](https://modelscope.cn/models/PaddlePaddle/ERNIE-4.5-0.3B-PT) | 34 | 魔搭 | — | 2025-06-29 | — |

## 最新动态（近 72 小时 · 30 条）

由模型厂商官方博客、科技媒体、Hacker News、Google News 与 OpenRouter 公告按免费 / 新模型 / 调价关键词自动筛出，按发布时间倒序；不调用模型。

- **[新模型]** [Google DeepMind Releases EmbeddingGemma for Biomedicine Embedding Model](https://www.marktechpost.com/2026/12/18/google-deepmind-embeddinggemma-for-biomedicine-open-medical-embedding-model/) — MarkTechPost · 12-18 22:43 · 海外
  > Google DeepMind released EmbeddingGemma for Biomedicine, an open 740M-parameter embedding model (440M active) that maps medical images, clin…
- **[新模型]** [RTX 4060 8GB 跑 350 亿参数大模型：加州大学伯克利分校推出 FreeToken，RTX 5090 速度 83 Token/s](https://www.ithome.com/1/044/304.htm) — IT之家 · 12-18 20:07 · 国内
  > IT之家 12 月 18 日消息，据 Wccftech 今日报道，加州大学伯克利分校（UC Berkeley）研究团队推出了一种开源 AI 推理系统 FreeToken。 该系统能够在单张工作站 GPU 上运行拥有 7530 亿参数的 MoE 大模型 GLM-5.2，同时还能让仅…
- **[免费]** [主流AI平台免费Token盘点：领取、验证与避坑指南](https://news.google.com/rss/articles/CBMiX0FVX3lxTE5nTjU4ekE1MVJST2NleldkbXhvOE5oejhCRHZBQUE2R0xUcmhhMDhiaXR2Nl9JTS1BdWN0eTQxbE1GeDNwcm9kRFFUMXFJZmVXdVJSaU5ldGxZaUlSOUpj?oc=5) — Google News·CSDN · 12-18 17:31 · 国内
  > 主流AI平台免费Token盘点：领取、验证与避坑指南 CSDN
- **[新模型]** [DeepSeek 上线“语音助手”，支持四种音色切换](https://www.oschina.net/news/504393) — 开源中国 · 12-18 16:40 · 国内
  > DeepSeek 已正式上线语音助手功能，支持陪聊、回答问题、查信息、帮写、帮分析，并提供四种音色，全部用海洋意象命名：贝壳、白浪、海星、暗潮。官方给的描述分别是百变活泼、明朗坚定、俏皮甜美、低沉浑厚——跟它那头鲸鱼标识是对得上的。 这件事不算突然。2026 年 9 月 12 日…
- **[新模型]** [Mistral AI Releases Mistral 5 Flash and Nano Open-Weight MoE Models](https://www.marktechpost.com/2026/12/18/mistral-5-flash-nano-open-weight-moe/) — MarkTechPost · 12-18 16:24 · 海外
  > Mistral AI released Mistral 5 Flash (422B total, 24B active) and Mistral 5 Nano (95B total, 6.7B active), open-weight MoE previews with 1M-t…
- **[新模型]** [Mistral AI发布高效开源模型Mistral 5 Nano/Flash，性能逼近顶级闭源模型](https://news.google.com/rss/articles/CBMiXkFVX3lxTE5LcF9DNng3UVhtYUluVlhnbnFjRkNKTTRZMXBLRDk4V1FGXzhHX2JzZThDdHY0LVpqMkk5Yl9PNno1VkpXS2hRSGlZMGpXMGx4c2hjT19LbVgtSjZDaXc?oc=5) — Google News·SmartHey · 12-18 14:54 · 国内
  > Mistral AI发布高效开源模型Mistral 5 Nano/Flash，性能逼近顶级闭源模型 SmartHey
- **[免费]** [CopilotKit Releases OpenBot: A Free Grok Bot alternative for Enterprises](https://www.marktechpost.com/2026/12/17/copilotkit-openbot-open-source-grok-bot-alternative/) — MarkTechPost · 12-18 10:26 · 海外
  > CopilotKit released OpenBot, an open-source agent workspace where every Bot gets its own sandboxed computer. Teams can self-host it on Kuber…
- **[新模型]** [Thinking Machines launches its real-time AI model in limited preview](https://techcrunch.com/2026/12/17/thinking-machines-launches-its-real-time-ai-model-in-limited-preview-about-seven-months-after-first-showing-it/) — TechCrunch AI · 12-18 09:32 · 海外
  > After a bumpy year, Murati's Thinking Machines delivered a small but real win -- the real-time AI model it said was coming.
- **[新模型]** [谷歌突然发布两款语音大模型！Gemini首次实现边看、边听、边说](https://www.infoq.cn/article/ID6JaD188Bir1ildILN4?utm_source=rss&utm_medium=article) — InfoQ 中文 · 12-18 07:39 · 国内
- **[新模型]** [Mistral Releases Two Open-Weight AI Models, Nano and Flash 5: how 7 outlets framed it](https://news.google.com/rss/articles/CBMizgFBVV95cUxOWWptaE5jZWFZdXktTVNhNFhfZGRLSDRIZUhCdHBYTVRhckVsT2YwRFVzWmtnUVNNVmpNUGxXdk9SMnlCV3JGRDFOX0JINndLQ2VKcHAyaWxkbVN5V0VOXzRoczlsSHpjVmc3b0hDQTJTd094RzBzSGx5WklaemtYMFp0ajZUa1hkaGV5LWh1cU1oOGlMWjVwbS10YWtjOFdJaHhRWnMxTEl4dWlhZ0gxNkgzZjVRaW1VOEFJaElfYmlOQlBwRUJSR2Z1SXJ4QQ?oc=5) — Google News·NewsCord · 12-18 04:38 · 海外
  > Mistral Releases Two Open-Weight AI Models, Nano and Flash 5: how 7 outlets framed it NewsCord
- **[新模型]** [豆包座舱助手“双擎版”发布：新增端侧多模态能力，AIVA ME7首发搭载](https://www.infoq.cn/article/pzKoB3DY4xykHSHE4YgK?utm_source=rss&utm_medium=article) — InfoQ 中文 · 12-18 04:16 · 国内
- **[新模型]** [Mistral releases Nano and Flash 5 open models to take on DeepSeek and Kimi](https://news.google.com/rss/articles/CBMipAFBVV95cUxQT1gxM2xKUlZYZU1pQ3ljSWI2dnVob0E4T1VnMUw5LXcyMlBkWXdvTm8waFRSeGMwZUd3OE5mVTNNZjIzbVNRNDh2Uk81QXQ4X0JiMFRmb19HUGlOXy00NmhvMENyWXVkZG1ZTW93LWRYaE9tMjc0Z0pfMkFUQTBjbHQxX1ByNkZJeElUMzhvbjFueUNxSzB2dndHMHBWSjliclA5Mw?oc=5) — Google News·Startup Fortune · 12-18 03:36 · 海外
  > Mistral releases Nano and Flash 5 open models to take on DeepSeek and Kimi Startup Fortune
- **[新模型]** [Mistral takes aim at China’s open AI dominance with two new models](https://techcrunch.com/2026/12/17/mistral-takes-aim-at-chinas-open-ai-dominance-with-two-new-models/) — TechCrunch AI · 12-18 02:29 · 海外
  > French AI startup Mistral has released two smaller, highly capable open-weight models that rival Chinese competitors on performance and effi…
- **[免费]** [Comfy Tatami: Open-Weight PBR Material Estimation, Free for Commercial Use](https://blog.comfy.org/p/comfy-tatami-open-weight-pbr-material) — Hacker News · 12-18 01:39 · 海外
  > Hacker News 讨论 0 条，3 分。
- **[新模型]** [Mistral released NemoChonk Nano & Flash open-weight models](https://news.google.com/rss/articles/CBMikgFBVV95cUxQX3RiUncxdl9keWsyZmtoMm10d3RJeDFrRWR0T1BIOEpDbDgtdVBGOXNER3VQemdWcU9oVHBBbDNrMnlvdG1YMTFmbktQTXdDLU1Fdm5wZTF0QlJhSk03Nl9QNDhvcTROdFVLOHpBVHZuMm5aQ0lmeU14bnRlZHo0UThNSjRGQ3hMVkN4VWk4YjdEZw?oc=5) — Google News·TestingCatalog AI News · 12-18 00:19 · 海外
  > Mistral released NemoChonk Nano & Flash open-weight models TestingCatalog AI News
- **[免费]** [轻量级AI模型免费开放API：开发者生态的变革与落地实践](https://news.google.com/rss/articles/CBMiW0FVX3lxTE8xUHl5aVNUUEw2dkpGcnI0dEtoSHVWcjVVd1BBQlhmWUpqSkp5UkZYdFJCTTU2MlY2eXUwTDNaQ1BKY1NpYkNzTGl4YUQyZGtvMXg5RWU0d1JOR3c?oc=5) — Google News·Baidu AI Cloud · 12-18 00:18 · 国内
  > 轻量级AI模型免费开放API：开发者生态的变革与落地实践 Baidu AI Cloud
- **[免费]** [推理成本不到7分钱！36B国产具身模型刷新榜单，现免费开放API](https://www.qbitai.com/2026/12/517829.html) — 量子位 · 12-17 19:50 · 国内
  > 跨本体跨任务零样本泛化
- **[新模型]** [DeepSeek开源昇腾推理代码之后，轮到用国产大模型反过来优化国产芯片](https://www.qbitai.com/2026/12/517805.html) — 量子位 · 12-17 18:54 · 国内
  > 国产算力生态迎来新变量
- **[免费]** [Is Google Gemini Free? Gemini AI Free Version Explained (2026)](https://news.google.com/rss/articles/CBMiS0FVX3lxTE5iREpNUDN0cWl4OUk2RWJuZHU1OUp5RVlQcXhjdmVISUtlb3NwZldETExEZnc5cHJJUm9BOGpxNmFHNjZvckFhVFdJZw?oc=5) — Google News·Fello AI · 12-17 16:00 · 海外
  > Is Google Gemini Free? Gemini AI Free Version Explained (2026) Fello AI
- **[新模型]** [国产开源大模型GLM-5.1正式发布：智能体工程领域的突破性进展](https://news.google.com/rss/articles/CBMiW0FVX3lxTE55TkN6OXV0Ym4wVGxpcGVOcnA5RXJTT0IxdTBDeDY0S2NNdXVXSEFEUTZVX1VkVmpaS0N2T21mVmdiYVlqTHRtbmpyUjZYSk04ekRfUzE4NE1TQkU?oc=5) — Google News·Baidu AI Cloud · 12-17 13:31 · 国内
  > 国产开源大模型GLM-5.1正式发布：智能体工程领域的突破性进展 Baidu AI Cloud
- **[新模型]** [腾讯混元发布Hy Image3.5，支撑精准可控的专业创作工作流](https://www.qbitai.com/2026/12/517675.html) — 量子位 · 12-17 11:24 · 国内
  > 内部盲测显示，Hy Image3.5较上一代Hy Image3.5 preview综合能力提升超过30%
- **[免费]** [AI free tier will be abused. Here's what we did about it](https://trytex.ai/blog/free-credit-is-cash) — Hacker News · 12-17 11:06 · 海外
  > Hacker News 讨论 1 条，4 分。
- **[免费]** [Gemini Live 1 对比 Sesame Preview：两个免费语音，一个 API](https://news.google.com/rss/articles/CBMid0FVX3lxTE5FeURXVHlSMjNHRTZkQnhNS01YUmdsQnFscUtITkJmRGRRakxRMmVXb2wxX1lTTmR0Zml5SVdmbjVhOFQwNzNSR0ZXM2dJeldRTjFqWEQ3WGgySEhTbGRjQ2drcndQblRENXRNZUNIcUdKcURpcmtF?oc=5) — Google News·OrcaRouter · 12-17 09:05 · 国内
  > Gemini Live 1 对比 Sesame Preview：两个免费语音，一个 API OrcaRouter
- **[免费]** [Gemini Live 1 vs Sesame Preview: Two Free Voices, One API](https://news.google.com/rss/articles/CBMib0FVX3lxTFBGNHExLWMtTTA1VVY4UjVQN1pLUjFyUm9EYWtZUHFBWVVmNFp2aGR5ODVaZjdyYTJGTnRVM0gxenVENTB1ZnJTY25UVVA3YTh1U2Q4ZFRIV3pSRE1uYmlzVHJaa28wZmt5YW1HQXh5UQ?oc=5) — Google News·OrcaRouter · 12-17 09:05 · 海外
  > Gemini Live 1 vs Sesame Preview: Two Free Voices, One API OrcaRouter
- **[免费]** [Gemini Live 1 在 Gemini 应用中免费开放：Duplex 1 仍仅限 API 使用](https://news.google.com/rss/articles/CBMihgFBVV95cUxPS2V1R1V6OTgwX0NtM1VKR2liWXZoY2Y4VktqWlFONFBLYVVIdDhVWUhrempFMFFwQnIta091dTZpbmtmNGdrREM3NnNrek04aTlrVHdtOHQ5MnkyeFBvazFCaFZlY2JNTUJBTHkxRU5rUFVMM09mTmtETnN4cWFSZm9SZWYxZw?oc=5) — Google News·OrcaRouter · 12-17 09:03 · 国内
  > Gemini Live 1 在 Gemini 应用中免费开放：Duplex 1 仍仅限 API 使用 OrcaRouter
- **[新模型]** [派早报：Google 发布决策模型 Gemini Decision 2 等](https://sspai.com/post/120876) — 少数派 · 12-17 08:40 · 国内
  > 字节跳动发布新款模型、微软推出多款小型 AI 模型等。 查看全文
- **[免费]** [混合思考模型开源与免费API调用：重塑AI开发者生态的技术实践](https://news.google.com/rss/articles/CBMiW0FVX3lxTE4yOXlEU0VpLXZWcmlEc1M4bGpVbUtpTjJTaHVVbXQ1cGpFYzlLRHVQd2ExSmYzOWgxS25TNGgxZlQ4NnZtM2JjWHAtei01enJNRlhNQ0U1RzhWRTQ?oc=5) — Google News·Baidu AI Cloud · 12-16 17:09 · 国内
  > 混合思考模型开源与免费API调用：重塑AI开发者生态的技术实践 Baidu AI Cloud
- **[免费]** [Best Free AI Models in 2026: Which Ones Cost Nothing and Where to Use Them](https://news.google.com/rss/articles/CBMiS0FVX3lxTE5FSGoyTkZPOWtOb0xLUld6QTBoamp3MGg0b2pjcURBaXk2dllWN3B6SlNvYUMxZzdIUnM2UG5JRlVvcDhoY1QxcVlBVQ?oc=5) — Google News·Fello AI · 12-16 16:00 · 海外
  > Best Free AI Models in 2026: Which Ones Cost Nothing and Where to Use Them Fello AI
- **[免费]** [免费大模型API接入实战：四大平台统一调用与避坑指南](https://news.google.com/rss/articles/CBMiX0FVX3lxTE5qNmthYjJJOXFWSl9NMkpqY1F2R1l4RlRCQ3dIeVExRk1IdHJSWkk5TXNLMzNodzJJTTBHdzRPWnZTcDVYcEN0M2RKdC1zZzhpV3FnZ0RpWHF2NUJmRW9z?oc=5) — Google News·CSDN · 12-16 02:35 · 国内
  > 免费大模型API接入实战：四大平台统一调用与避坑指南 CSDN
- **[免费]** [大模型限时免费别急着领：先看懂免费形态与评估方法](https://news.google.com/rss/articles/CBMiX0FVX3lxTE9CWkFoNWhwci1yTk1vY2hwMG9BNTIxenh5MjRhczFWVFNSbXNjZGM5b2ExYzRyVlNqNTExV1pINV9xelY1NzlxSzduYVhqTmJrdWtickZQM2tqQzEyYVJJ?oc=5) — Google News·CSDN · 12-16 02:02 · 国内
  > 大模型限时免费别急着领：先看懂免费形态与评估方法 CSDN

*本期由程序抓取 OpenRouter、魔搭、Vercel AI Gateway、Kilo Code、OpenCode Zen、AirForce、Pollinations 公开接口与 RSS / Hacker News / Google News / OpenRouter 公告，并合并人工维护的免费渠道清单生成，不调用任何大模型；免费额度、限速与条款随时调整，请以各平台官网控制台为准。生成时间 2026-12-18T14:54:23。*
