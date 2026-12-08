![技术精选封面](new-cover.png)

# 本地跑大模型、Chrome 变 CLI、安全漏洞预警：5 个技术更新

> magnitude 让普通电脑跑大模型；OpenCLI 把网站变成命令行；HashiCorp 发安全预警；卡巴斯基揭露 AI 仿冒攻击；Strata 更新本地推理工具。

---

最近的消息集中在本地工具链和安全预警。从普通硬件跑 LLM 到浏览器自动化交给 Agent，再加上大厂安全补丁和恶意软件趋势，这几个环节都值得看。

## 本期速览

01　开源引擎 magnitude 让普通 PC 跑通 LLM 推理
02　OpenCLI 把网站变 CLI，支持 170+ 站点适配器
03　HashiCorp 发布 CI 系统安全更新，建议立即检查
04　卡巴斯基：AI 仿冒恶意软件数量增长 3 倍
05　Strata 0.2.29 更新，6G 显存跑通 Qwen4-35B

---

## 01　开源引擎 magnitude 让普通 PC 跑通 LLM 推理

`AI`　·　GitHub Trending

magnitudedev 发布了开源 Rust 项目 magnitude，这是一个推理引擎，能调度 GPU、RAM 和 SSD 来处理模型。它兼容 Apple Silicon、NVIDIA、AMD、Intel 以及纯 CPU 环境，让大模型能在日常 Mac 和 PC 上运行。仓库当前 1.2 万 star，单日增长 1400+。对于不想租云主机、想用现有硬件验证模型效果的开发者，这个方案省去了不少环境配置麻烦。

> **点评**　适合想低成本本地验证模型的开发者，硬件门槛大幅降低。

原文：[查看来源](https://github.com/magnitudedev/magnitude)

---

## 02　OpenCLI 把网站变 CLI，支持 170+ 站点适配器

`AI`　·　GitHub Trending

jackwener 开源了 OpenCLI，一个 JavaScript 工具，能让 AI Agent（如 Claude Code, Cursor, MCP）自动操作已登录的 Chrome 浏览器。它内置了 170 个网站适配器，并提供通用浏览器原语，让开发者能把任意网站变成命令行工具。仓库累计 3.2 万 star。这个工具解决了 Agent 处理需要登录态网页任务时的麻烦，让自动化测试和数据抓取更贴近人工操作习惯。

> **点评**　对写自动化脚本的人有用，省去了处理 Cookie 和 JS 渲染的麻烦。

原文：[查看来源](https://github.com/jackwener/OpenCLI)

---

## 03　HashiCorp 发布 CI 系统安全更新，建议立即检查

`安全`　·　Hacker News

HashiCorp 发布了关于其 CI 系统的安全更新，在 Hacker News 引发 212 条讨论。作为 DevOps 基础设施的核心，HashiCorp 的产品（如 Terraform）被大量使用。对于使用其云产品或管理私有集群的团队，安全更新意味着潜在的攻击面变化。开发者需要关注官方公告，检查是否存在相关的依赖项或配置风险，防止供应链漏洞被利用。

> **点评**　用 HashiCorp 服务或工具的团队必须看，避免中招。

原文：[查看来源](https://discuss.hashicorp.com/t/hcsec-2026-64-security-update-regarding-hashicorp-ci-systems/78844)

---

## 04　卡巴斯基：AI 仿冒恶意软件数量增长 3 倍

`安全`　·　IT之家

卡巴斯基发布的《2026 年安全公告》显示，平均而言新发现 52.2 万个恶意文件，同比增长 4.4%。更值得注意的是，伪装成热门 AI 工具的恶意软件检测量增长了 3 倍。攻击者正利用 ChatGPT、Claude、DeepSeek 等品牌的影响力，诱导用户下载恶意应用。技术用户在使用第三方 AI 插件或下载模型时，需警惕非官方渠道，避免被仿冒包注入后门。

> **点评**　下载 AI 工具要看清来源，别为了省事点陌生链接。

原文：[查看来源](https://www.ithome.com/1/038/940.htm)

---

## 05　Strata 0.2.29 更新，6G 显存跑通 Qwen4-35B

`AI`　·　小众软件

本地大模型工具 Strata 更新到 0.2.29 版本。新版本支持在普通电脑上运行本地模型，针对 Qwen4-35B-A3B 提供了 6GB 显存的配置方案。这对于没有高端 GPU 的用户来说是个好消息，意味着用核显或入门级独显也能跑起百亿参数级的模型。工具持续降低门槛，让“本地部署”不再只是土豪的专利，适合想在家折腾私有模型的场景。

> **点评**　显卡不够用的人有福了，小显存也能跑大模型。

原文：[查看来源](https://www.appinn.com/strata-0-2-29)

---

## 写在最后

本地工具好用了，但供应链风险也在增加。最近有遇到 AI 工具报错或安全问题的，可以聊聊。
