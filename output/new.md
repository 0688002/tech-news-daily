![技术精选封面](new-cover.png)

# 美团LongCat开源1.6万亿参数，Cloudflare CLI 1.0上线

> 栏目：开源项目

> 美团开源LongCat-2.5，MIT协议支持商用；Cloudflare CLI 1.0 GA，兼顾人类与Agent；蚂蚁发布LingDT加速Agent中间决策；Unsloth支持本地训练多模态；LangBot提供多平台IM机器人开发方案。

> 本文由 AI 辅助生成，信息来自公开来源，细节请以原文为准。

---

近期开源与AI工具圈动作频繁。国内厂商将自研模型和Agent基建开放出来，方便企业接入；海外工具也在转向Agent友好。本地跑多模态、搭企业IM机器人，多了几个现成选项。

## 本期速览

01　美团 LongCat-2.5 正式开源：从看见，到抵达
02　Cloudflare CLI 1.0 GA：人类与Agent共用入口
03　蚂蚁发布LingDT-Decision-Fast：加速Agent中间决策
04　Unsloth新增Qwen4与FLUX支持，本地训练多模态
05　LangBot 2万星：多平台IM机器人开发平台

---

## 01　美团 LongCat-2.5 正式开源：从看见，到抵达

`AI`　·　美团技术团队

美团开源LongCat-2.5，MIT协议，允许商用推理和二次训练，不用额外授权。国内开发者能直接拿权重，在本地或私有云部署多模态Agent服务，不依赖API，减轻数据合规和成本压力。

> **点评**　适合需要私有化部署多模态Agent的大中型企业。

> **国内**　模型开源可国内直接获取，支持商用，无需额外授权。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 02　Cloudflare CLI 1.0 GA：人类与Agent共用入口

`开源/编程`　·　开源中国

Cloudflare发布cf 1.0 CLI，定为所有项目的默认命令行入口。包含2900多条命令，设计时考虑人类和编码Agent两种使用者。写自动化脚本或让LLM Agent操作Cloudflare资源时，能直接调这套标准命令，不用解析网页或写私有API封装。对用Java/后端技术栈的人，CI/CD或运维Agent里管Cloudflare服务更简单，命令语义清晰，文档全。

> **点评**　适合在Cloudflare上部署服务并尝试Agent自动化的团队。

> **国内**　Cloudflare国内访问受限，主要适合有海外节点需求的开发者。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 03　蚂蚁发布LingDT-Decision-Fast：加速Agent中间决策

`AI`　·　开源中国

蚂蚁数科发布LingDT-Decision-Fast-1.0，专攻Agent执行任务时的中间判断速度。传统LLM逐token生成，在频繁调工具、选分支或抽信息时延迟高。这模型基于百灵Ling底座，架构上不逐token生成，针对“选哪个工具”“走哪个分支”这类高频微决策做了加速。建复杂多步骤Agent系统的开发者，响应延迟能降不少，交互更顺，适合高并发、低延迟的决策密集场景，比如电商推荐链路或实时风控。

> **点评**　适合构建高并发Agent系统、关注延迟优化的后端开发者。

> **国内**　蚂蚁国内模型，生态内可用，适合国内业务场景集成。

原文：[查看来源](https://www.oschina.net/news/504162)

---

## 04　Unsloth新增Qwen4与FLUX支持，本地训练多模态

`AI`　·　GitHub Trending

Unsloth更新，支持Qwen4、DeepSeek-V4.1、FLUX等新模型，提供本地UI跑和训练LLM及扩散模型。支持GGUF和MLX格式，本地部署门槛降低。有消费级显卡的开发者，不用配复杂环境，桌面端就能做模型微调或推理。新增FLUX（图像生成）支持，意味着本地能试多模态生成，不只文本。工具链变轻，个人开发者验证创意不用等云端算力。

> **点评**　适合拥有NVIDIA显卡、想本地实验多模态生成的极客。

> **国内**　工具开源可国内下载，但部分依赖库需网络访问受限绕过获取。

原文：[查看来源](https://github.com/unslothai/unsloth)

---

## 05　LangBot 2万星：多平台IM机器人开发平台

`开源/编程`　·　GitHub Trending

LangBot是生产级多平台智能机器人开发平台，GitHub Star超2万，支持Discord、Slack、Telegram、WeChat（企业微信、公众号）、飞书、钉钉、QQ等。内置Agent编排、知识库管理和插件系统，开发者靠配置文件或API就能快速部署对话机器人。对国内开发者，微信、钉钉、飞书支持很关键，直接对接企业办公场景。比从零搭Bot框架，LangBot有成熟的鉴权、消息路由和日志机制，适合想快速上企业IM助手的团队，省掉底层协议处理的重复活。

> **点评**　适合需要快速部署企业IM助手、不想处理底层协议的团队。

> **国内**　支持微信、钉钉、飞书等国内平台，中文文档友好。

原文：[查看来源](https://github.com/langbot-app/LangBot)

---

## 写在最后

模型开源让门槛降低，工具链更新让Agent开发更顺手。目前在Agent开发中卡在哪？是模型能力还是工程落地？欢迎留言。
