![技术精选封面](new-cover.png)

# 6G 显存跑 35B 模型，Agent 工具链在变化

> 本地 LLM 门槛降低，6G 显存即可运行 Qwen4-35B。OpenCLI 等开源工具让浏览器变成 CLI，Agent 可直接操作网页。卡巴斯基报告称 AI 仿冒攻击激增 3 倍，开发者需注意供应链安全。

---

本地化和 Agent 化正在改变技术栈。硬件上，显存不再是运行大模型的硬性瓶颈；软件上，Agent 工具开始接管浏览器交互；安全上，AI 品牌成了恶意软件的伪装外衣。工具链变碎片化，对开发者既是机会也是挑战。

## 本期速览

01　Magnitude：开源引擎让大模型在普通 PC 上跑起来
02　OpenCLI：让任意网站变成 CLI，给 Agent 装浏览器手
03　Strata 0.2.29：6G 显存本地跑 Qwen4-35B-A3B
04　卡巴斯基：AI 仿冒攻击增 3 倍，别乱装
05　Chrome DevTools MCP：给 Coding Agent 配检查镜

---

## 01　Magnitude：开源引擎让大模型在普通 PC 上跑起来

`AI`　·　GitHub Trending

Rust 编写的开源推理引擎 Magnitude 将模型分散到 GPU、RAM 和 SSD，支持 Apple Silicon、NVIDIA、AMD 等日常设备运行大模型。它不依赖特定厂商硬件，纯 CPU 也能工作。开发者不必为跑通某个模型再买新显卡。想在公司笔记本或旧 Mac 上部署 LLM 的场景，这是一个现成方案，省去了自己写显存分片逻辑的麻烦。上手简单，适合想快速验证本地推理可行性的团队。

> **点评**　适合不想被硬件锁死的开发者，直接省一笔显卡钱。

原文：[查看来源](https://github.com/magnitudedev/magnitude)

---

## 02　OpenCLI：让任意网站变成 CLI，给 Agent 装浏览器手

`开源/编程`　·　GitHub Trending

JavaScript 项目 OpenCLI 提供 170 多个内置站点适配器，让 Claude Code、Cursor 等 AI Agent 能直接操作已登录的 Chrome 浏览器。它把网页交互变成命令行动作，Agent 不再需要模拟点击或解析 DOM，而是通过通用浏览器原语执行任务。这对需要自动化内部系统、SaaS 后台的用户很实用，尤其是那些没有开放 API 的场景。配合 MCP 使用，能把现有 Web 应用快速变成 Agent 可用的工具集，降低集成成本。

> **点评**　适合需要让 Agent 操作网页但无 API 可用的场景。

原文：[查看来源](https://github.com/jackwener/OpenCLI)

---

## 03　Strata 0.2.29：6G 显存本地跑 Qwen4-35B-A3B

`软件/效率`　·　小众软件

Strata 更新到 0.2.29 版本，新增对 Qwen4-35B-A3B 的支持。按开发者配置，6GB 显存即可在普通电脑上运行该模型。这让中端显卡甚至集成显卡用户也能体验 35B 级别的大模型推理。对于习惯本地部署、不想数据上云的开发者，这是一步到位的方案。无需额外编写量化或分片逻辑，GUI 界面直接加载 GGUF 或 MLX 格式权重，降低试错成本，适合想快速验证模型效果的工程师。

> **点评**　显存受限用户的福音，不用攒钱升级硬件。

原文：[查看来源](https://www.appinn.com/strata-0-2-29)

---

## 04　卡巴斯基：AI 仿冒攻击增 3 倍，别乱装

`安全`　·　IT之家

卡巴斯基《2026 年安全公告》显示，全球伪装成热门 AI 工具的恶意软件检测量同比增长 3 倍，ChatGPT、Claude、DeepSeek 等产品常被冒充。攻击者利用 AI 品牌影响力诱导用户下载恶意应用。对开发者而言，这意味着从非官方渠道下载“AI 插件”或“CLI 工具”的风险大增。务必核实来源，检查软件签名，避免在 CI/CD 或生产环境引入未审计的依赖。AI 工具链本身成了新的攻击面。

> **点评**　警惕来路不明的 AI 工具，别把后门引进仓库。

原文：[查看来源](https://www.ithome.com/1/038/940.htm)

---

## 05　Chrome DevTools MCP：给 Coding Agent 配检查镜

`开源/编程`　·　GitHub Trending

Chrome 官方推出 chrome-devtools-mcp，让编码 Agent 能直接调用 Chrome DevTools 能力。它暴露 DevTools 协议，使 Agent 可以查询网络请求、分析性能、调试 DOM。对前端开发 Agent 来说，这消除了“盲操作”的局限，能基于真实渲染数据做决策。TypeScript 实现，6.2 万星，生态成熟。接入 MCP 后，Cursor 或 Claude Code 能在写代码时同步调试，减少人工介入，提升端到端开发效率。

> **点评**　前端 Agent 开发者的必备工具，调试不再靠猜。

原文：[查看来源](https://github.com/ChromeDevTools/chrome-devtools-mcp)

---

## 写在最后

工具迭代快，硬件门槛低，安全边界模糊。你在使用本地推理或集成 Agent 工具时遇到过什么坑？
