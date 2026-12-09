![技术精选封面](new-cover.png)

# 美团开源万亿参数模型，Claude 与 Knuth 对话

> 栏目：开源项目

---

参数规模不再是大模型竞争的唯一标准。国内厂商开始开放模型权重，工具链为AI代理做适配，学界也在重新审视人机协作的边界。

## 本期速览

美团开源 1.6 万亿参数多模态模型，蚂蚁发布高速决策模型，Cloudflare CLI 拥抱 Agent。Knuth 用 Claude 编程引热议，Stanford 拆解编码 Agent 原理。

---

## 01　美团开源 LongCat-2.5，MIT 协议可商用

`AI`　·　美团技术团队

美团正式开源 LongCat-2.5，采用 MIT 协议。相比 2.0，强化了原生视觉理解与智能体编程能力。开发者无需额外授权，可直接用于推理部署与二次训练。对于想跑本地大模型或微调特定 Agent 的团队，这是个大块头。

> **点评**　适合有高端算力，想微调多模态 Agent 的团队。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 02　Knuth 讲座：Claude 与计算机编程艺术

`AI`　·　Hacker News

Donald Knuth 的讲座在 Hacker News 引发 610 条讨论，热度高达 954 分。这位《计算机程序设计艺术》作者探讨 AI 对编程的影响，直言 AI 并未完全取代人类，但在特定任务上展现了惊人潜力。讲座强调算法思维在 AI 时代的重要性，提醒开发者关注计算复杂度而非仅依赖工具。对于技术宅，这是理解 AI 编程本质的必读内容。

> **点评**　经典著作作者谈 AI，视角独特，适合算法爱好者。

原文：[查看来源](https://www.lesswrong.com/posts/g4fRpj6S9joAhSkWk/donald-knuth-near-the-end)

---

## 03　Cloudflare CLI 1.0 发布，面向人类与 Agent

`开源/编程`　·　开源中国

Cloudflare官方CLI工具cf 1.0正式通用可用，成为所有项目的默认推荐。它的核心特点是“One CLI for all of Cloudflare, built for humans and coding agents”。命令设计同时照顾人类阅读和Agent解析，包含2900多条指令。使用AI Agent写代码的开发者，可以直接通过CLI调用Cloudflare服务，省掉中间的适配层。

> **点评**　用 Cloudflare 服务的团队，可直接集成进 Agent 工作流。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 04　蚂蚁发布 LingDT-Decision-Fast-1.0，加速 Agent 决策

`AI`　·　开源中国

蚂蚁数科发布LingDT-Decision-Fast-1.0，专门优化Agent运行中的高频判断。传统模型逐个token生成答案，这个模型直接输出决策结果。适合工具选择、分支判断、信息抽取等任务。单次动作虽然简单，但高频调用时延迟会累积。构建复杂Agent系统的开发者用它能降低推理成本，加快响应速度。

> **点评**　适合高频调用决策场景，降低 Agent 运行延迟。

原文：[查看来源](https://www.oschina.net/news/504162)

---

## 05　Stanford 讲座：解析 SWE-agent 与 Claude Code

`AI`　·　YouTube 热门

讲座拆解编码Agent的工作机制，对比SWE-agent和Claude Code的架构差异。从任务分解到代码生成，再到测试反馈和迭代优化，一步步讲清楚。想自己搭编码Agent，或者想搞懂现有工具局限的开发者，这讲值得看。

> **点评**　想搞懂编码 Agent 内部原理，看这讲就够了。

原文：[查看来源](https://www.youtube.com/watch?v=kx6314HoVPI)

---

## 写在最后

工具在变，但工程师的判断力没变。AI到底是替代你，还是帮你干活，看你怎么用。
