![技术精选封面](new-cover.png)

# 美团开源万亿参数模型，Cloudflare CLI 1.0 上线

> 栏目：开源项目

---

国产大模型开源提供万亿参数选项，开发工具链开始适配 AI Agent。从本地环境到云端命令，都在调整以配合人机协作的新流程。

## 本期速览

美团 LongCat-2.5 开源，蚂蚁推出决策模型，Cloudflare CLI 1.0 适配 Agent，LangBot 多平台机器人，本地 AI 工作室发布。

---

## 01　美团 LongCat-2.5 开源，支持商用二次训练

`开源/编程`　·　美团技术团队

美团开源 LongCat-2.5，采用 MIT 协议，允许商用推理部署与二次训练，无需额外授权。相比前代，强化了原生视觉理解与智能体编程能力，针对长程智能体任务优化。对需私有化部署的团队，MIT 协议法律风险低，可直接集成到后端服务。激活参数适中，适合高端 GPU 集群运行，无需依赖昂贵专用硬件。

> **点评**　MIT 协议降低商用门槛，适合有算力条件的团队自研。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 02　Cloudflare CLI 1.0 发布，专为编码 Agent 设计

`开源/编程`　·　开源中国

Cloudflare CLI 工具 cf 1.0 正式 GA，定为所有项目的默认 CLI。核心定位：“One CLI for all of Cloudflare, built for humans and coding agents”。命令接口经过优化，方便 LLM 调用。工具包含 2900 多条命令，覆盖计算、网络、存储全栈服务。对习惯手动操作的用户，1.0 提升了兼容性；对使用 AI 辅助编程的开发者，标准化接口让 Agent 更稳定地管理云资源，减少版本不一致导致的错误。

> **点评**　对 AI 友好的 CLI 接口，提升 Agent 运维稳定性。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 03　LangBot：支持企业微信和飞书的生产级 Agent 平台

`开源/编程`　·　GitHub Trending

LangBot 是生产级多平台智能机器人开发平台，基于 Python 构建，Star 数突破 2 万。支持 Discord、Telegram 等海外平台，深度适配国内企业微信、飞书、钉钉和 QQ。内置 Agent、知识库编排和插件系统，无需从零搭建后端即可生成 IM 机器人。后端开发者可易二次开发；运维团队可直接搭建内部客服或通知系统。无需 Docker，单机运行，降低部署复杂度，适合快速验证 AI 聊天场景。

> **点评**　开箱即用的国内 IM 平台支持，省去适配工作。

原文：[查看来源](https://github.com/langbot-app/LangBot)

---

## 04　蚂蚁发布 LingDT-Decision-Fast-1.0，决策与信息抽取模型

`AI`　·　开源中国

蚂蚁数科发布 LingDT-Decision-Fast-1.0，针对 Agent 运行中高频简单判断任务优化。传统 LLM 逐 token 生成答案，速度慢且算力浪费大。LingDT 基于百灵 Ling 系列架构，专门优化工具选择、分支判断、订单号抽取等动作，在决策速度和准确率上做专项训练。适合高并发处理简单逻辑判断的金融或电商后端系统，能降低推理成本，提升 Agent 响应速度，避免简单任务调用复杂大模型。

> **点评**　小模型专用化适合高频简单任务，降低推理成本。

原文：[查看来源](https://www.oschina.net/news/504162)

---

## 05　locally-uncensored：免 Docker 的本地一站式 AI 工作室

`软件/效率`　·　GitHub Trending

GitHub 项目 locally-uncensored 提供桌面端本地 AI 工作室，支持聊天、图像生成、视频生成及代码 Agent。特点是无 Docker、无终端、无云端依赖，Windows 和 Linux 可直接运行。简化本地部署流程，使用 TypeScript 开发，代码透明可二次定制。作为新兴项目，稳定性需实测。适合在离线环境体验多模态 AI 能力，或对云厂商隐私政策敏感、网络环境受限的开发者。

> **点评**　开箱即用的本地方案，省去环境配置麻烦。

原文：[查看来源](https://github.com/PurpleDoubleD/locally-uncensored)

---

## 写在最后

工具链向 Agent 靠拢，大模型开源提供更多选择。你会用本地模型替换云端 API 吗？分享你的部署经验。
