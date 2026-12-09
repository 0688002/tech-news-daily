![技术精选封面](new-cover.png)

# LongCat 开源、本地 AI 全家桶与 Cloudflare CLI 1.0

> 栏目：开源项目

---

这组动态集中在本地化与 Agent 原生工具上。大模型不再只依赖云端，轻量级本地工具降低了私有化部署门槛；同时，基础设施工具开始适配 AI 编码 Agent，从代码生成到环境管理，开发工作流正在被重新组织。

## 本期速览

美团 LongCat-2.5 开源，支持商用与二次训练；LocalAI 工具上新，无 Docker 即可本地运行聊天、生图与代码 Agent；Cloudflare CLI 1.0 发布，面向人类与编码 Agent。

---

## 01　美团 LongCat-2.5 正式开源，MIT 协议

`AI`　·　美团技术团队

美团开源 LongCat-2.5，该模型面向长程智能体任务，原生支持多模态。核心在于采用 MIT 协议，明确支持商用推理与二次训练，无需额外授权。对处理复杂多步任务的企业应用是利好，开发者可在掌控数据的前提下灵活调整模型行为。

> **点评**　适合 Agent 开发，商用无门槛。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 02　本地 AI 全家桶：聊天、生图、代码 Agent

`开源/编程`　·　GitHub Trending

GitHub 新项目 locally-uncensored 提供桌面端 AI 工作站。它整合聊天、图像生成、视频生成和代码 Agent，完全免费开源。最大卖点是零门槛：支持 Windows 和 Linux，无需 Docker、命令行或云端服务。对希望私有化 AI 能力但不想折腾开发环境的开发者，这是一个开箱即用的选择。

> **点评**　适合想用本地 AI 但怕折腾环境的人。

原文：[查看来源](https://github.com/PurpleDoubleD/locally-uncensored)

---

## 03　Cloudflare CLI 1.0：为 Agent 设计

`软件/效率`　·　开源中国

Cloudflare 官方 CLI 工具 cf 1.0 正式 GA。官方将其定为所有 Cloudflare 项目的默认推荐工具。亮点在于重新定位：不仅面向人类开发者，也明确支持编码 Agent。官方介绍中提到“为人类和编码 Agent 打造”，并拥有近 3000 条命令。这意味着 CLI 的交互逻辑与输出格式对 AI 更友好，可直接接入自动化工作流，减少 Agent 操作基础设施时的解析错误。

> **点评**　Agent 写代码，工具也得跟上。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 04　LangBot：生产级多平台 IM 机器人平台

`开源/编程`　·　GitHub Trending

开源项目 LangBot 提供生产级智能体 IM 机器人开发能力。支持 Discord、Slack、Telegram 及国内企业微信、飞书、钉钉、QQ 等平台。架构包含 Agent 编排、知识库与插件系统，允许构建具长期记忆和业务逻辑的机器人。对需跨平台部署客服或内部助手的团队，LangBot 提供一站式方案，减少针对不同平台的适配重复劳动。

> **点评**　一套代码通吃国内外 IM 平台。

原文：[查看来源](https://github.com/langbot-app/LangBot)

---

## 05　unsloth 82k Star：本地 LLM 训练利器

`AI`　·　GitHub Trending

核心功能提供本地 UI，支持 GGUF、MLX 等格式，涵盖 Qwen、DeepSeek、Gemma 等模型。支持从运行到微调的全流程，降低消费级显卡微调门槛。对资源有限、需极致优化的团队，该工具是当前本地私有化部署大模型的首选之一。

> **点评**　本地微调门槛低，适合小团队。

原文：[查看来源](https://github.com/unslothai/unsloth)

---

## 写在最后

工具在变，核心仍是可控。LongCat 的 MIT 协议和 CF CLI 的 Agent 适配，都在解决同一问题：让 AI 真正落到业务流里。你的工作流中，哪一环最该先交给 Agent？
