![技术精选封面](new-cover.png)

# 美团开源万亿模型，蚂蚁发决策快模型，Agent工具链补齐

> 栏目：开源项目

---

近期大厂在Agent基础设施上动作密集。美团将1.6万亿参数模型开源，蚂蚁发布解决决策卡顿的专用模型，Cloudflare CLI也明确支持编码Agent。这批更新指向同一方向：Agent从演示走向生产，配套工具正在快速完善。

## 本期速览

美团LongCat-2.5开源，蚂蚁LingDT解决Agent决策慢，Cloudflare CLI适配编码Agent。大厂在Agent基础设施上动作密集，开发者可关注这些国产模型与工具。

---

## 01　美团LongCat-2.5正式开源，MIT协议免费商用

`AI`　·　美团技术团队

美团开源面向长程智能体任务的原生多模态模型LongCat-2.5，采用MIT协议，支持商用部署与二次训练。开发者可直接拉取权重进行微调或部署，适用于处理复杂视觉与逻辑推理的场景，国内团队无需额外授权即可集成。

> **点评**　MIT协议降低使用门槛，适合有Agent落地需求的团队直接调用。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 02　蚂蚁LingDT发布，解决Agent逐token生成卡顿

`AI`　·　开源中国

蚂蚁数科发布LingDT-Decision-Fast-1.0，针对Agent在工具选择和分支判断中因逐token生成导致的延迟问题。该模型基于百灵Ling构建，放弃自回归生成，直接输出决策结果以优化高频短决策场景。在复杂Agent工作流中引入此模型可显著降低链路延迟，避免在简单判断上消耗推理资源，适合对时延敏感的在线服务。

> **点评**　针对决策延迟的专用模型，工程实用性强，适合高并发场景。

原文：[查看来源](https://www.oschina.net/news/504162)

---

## 03　Cloudflare CLI 1.0 GA，明确支持编码Agent

`软件/效率`　·　开源中国

Cloudflare CLI工具cf 1.0正式发布GA版本，定位为所有Cloudflare项目的默认CLI。设计目标明确包含为人类和编码Agent构建，提供超过2900条命令接口。开发者可让Cursor或Cline等编码Agent直接通过CLI操作Cloudflare资源，如配置DNS或部署Workers。对使用Cloudflare基础设施的团队，这是一套标准化的Agent操作接口，能减少手写脚本成本并提升自动化部署稳定性。

> **点评**　Agent友好型CLI，简化Cloudflare上的自动化运维流程。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 04　美团AIDE实践：数据研发Agent全流程落地

`AI`　·　美团技术团队

美团技术团队分享AIDE数据研发Agent实践，将跨系统数据研发工作组织为面向Agent的流程。平台整合工具、规范与业务知识，支持需求澄清、方案设计、开发、测试和上线全流程。知识库语义层按业务域组织，帮助Agent理解业务并选择资产，关键决策保留人工确认，权限与安全由平台校验。这套实践展示了如何将企业内部隐性知识结构化，让Agent在真实生产环境中执行复杂任务，对国内大型互联网公司的数据工程团队有参考价值。

> **点评**　企业级Agent落地案例，知识工程细节可供借鉴。

原文：[查看来源](https://tech.meituan.com/2026/12/03/Agent-AIDE-in-meituan.html)

---

## 05　LangBot开源平台，支持微信钉钉等多端Agent

`开源/编程`　·　GitHub Trending

开源项目LangBot是生产级多平台智能机器人开发平台，支持Agent、知识库编排和插件系统。覆盖Discord、Slack、Telegram以及国内的微信、飞书、钉钉、QQ等主流IM平台。Python开发，累计Star数超过2万。对于需要快速搭建客服或内部工具机器人的开发者，LangBot提供现成的多通道接入能力，省去针对不同平台协议适配的麻烦，国内开发者可直接用于构建基于LLM的IM机器人。

> **点评**　覆盖国产IM平台，省去协议适配工作，适合快速原型开发。

原文：[查看来源](https://github.com/langbot-app/LangBot)

---

## 写在最后

这批项目覆盖了Agent的执行与决策环节。模型更轻量，工具接口更标准，落地门槛随之降低。如果你的业务遇到决策延迟或多端适配难题，可以参考文中方案调整架构。
