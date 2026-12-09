![技术精选封面](new-cover.png)

# 美团开源1.6万亿参数模型，Cloudflare CLI 1.0 上线

> 栏目：开源项目

---

这批消息里，大模型走出了聊天框。美团将1.6万亿参数多模态模型开源，蚂蚁针对Agent决策发布了专用小模型。基础设施层也在适配，Cloudflare CLI同时服务人类和代码智能体。这是从“用AI”转向“造AI工作流”的阶段。

## 本期速览

美团LongCat-2.5开源，主打多模态智能体；Cloudflare CLI 1.0 兼容Agent；蚂蚁推出决策模型；Knuth谈Claude；LangBot多平台接入。

---

## 01　美团发布LongCat-2.5：1.6万亿参数原生多模态模型

`AI`　·　美团技术团队

美团发布LongCat-2.5，总参数1.6万亿，每token激活约480亿。基于LongCat-2.0增强，重点在原生视觉理解与智能体编程，面向长程任务。对后端开发者，处理多步骤、需视觉反馈的Agent任务时，多了个国产基座选项。结构偏MoE，激活比例低，推理成本可控。

> **点评**　长程Agent任务基座，适合有视觉需求的生产环境。

> 国内可访问，开源版预计支持商用部署。

原文：[查看来源](https://tech.meituan.com/2026/11/02/Meituan-LongCat-2.5.html)

---

## 02　美团LongCat-2.5正式开源，MIT协议免费商用

`AI`　·　美团技术团队

美团开源LongCat-2.5，采用MIT协议。开发者可免费用于商用推理和二次训练，无需额外授权。对搭建企业级Agent系统的团队，MIT协议去除了法律顾虑。相比闭源，开源权重允许本地或私有云部署，数据不出域。这是国内大厂在开源策略上的明确动作，意在建立生态。

> **点评**　MIT协议无门槛，适合企业直接集成到生产环境。

> 开源权重国内可下载，无网络访问壁垒。

原文：[查看来源](https://tech.meituan.com/2026/11/10/Meituan-LongCat-2.5-Open-Source.html)

---

## 03　蚂蚁LingDT-Decision-Fast：不逐token生成的决策模型

`AI`　·　开源中国

蚂蚁数科发布LingDT-Decision-Fast-1.0，针对Agent任务中高频判断动作，如选工具、走分支、抽取订单号。传统LLM逐token生成延迟高，该模型基于百灵Ling系列，用非自回归方式一次性输出决策。适合对延迟敏感、调用次数多的Agent中间件。单次任务简单，但累积耗时是瓶颈，该模型解决此问题。

> **点评**　专攻高频判断场景，降低Agent响应延迟。

> 蚂蚁发布，国内API或开源渠道预计可用。

原文：[查看来源](https://www.oschina.net/news/504162)

---

## 04　Cloudflare CLI 1.0 GA，2900条命令支持Agent

`软件/效率`　·　开源中国

Cloudflare CLI 1.0正式可用，官方定位“给人和编码Agent都适用”。含2900多条命令，覆盖所有项目。设计允许LLM直接调用CLI管理边缘配置、部署项目。对使用Cloudflare的开发者，可通过Agent用自然语言管理基础设施，无需手拼命令。它是Agent与DevOps工具链结合的关键环节。

> **点评**　DevOps入口Agent化，适合管理Cloudflare资源。

> 海外服务，国内访问需代理，CLI工具本身开源。

原文：[查看来源](https://www.oschina.net/news/504159/cloudflarecli-1-0-general-availability)

---

## 05　Knuth谈Claude与计算机编程艺术，HN热议943分

`科技/商业`　·　Hacker News

Donald Knuth就“Claude与计算机编程艺术”发表观点，在Hacker News获943分、602条讨论。作为计算机科学泰斗，他对LLM编程的看法具风向标意义。文章探讨AI是否改变“编程艺术”本质。对资深开发者，这关乎未来技能树规划：学提示工程还是坚持底层算法？Knuth的回答值得一读。

> **点评**　泰斗视角看AI编程，适合资深架构师阅读。

> 海外社区讨论，中文圈已有大量译文传播。

原文：[查看来源](https://www.lesswrong.com/posts/g4fRpj6S9joAhSkWk/donald-knuth-near-the-end)

---

## 写在最后

开源模型的MIT协议和专用决策模型出现，Agent基础设施在成熟。看看现有技术栈，有多少部分是为Agent预留接口的。评论区说说你的实践。
