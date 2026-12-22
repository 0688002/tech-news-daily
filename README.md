# 柠萌博客 · 技术新闻

每天自动从 GitHub Trending、Hacker News、Reddit、YouTube、AI skill/工具源和二十个中文科技源抓新闻，
用大模型挑出当天最有价值的 5 条、写成中文总结，输出一篇**全内联样式、可直接粘贴进编辑器**的 HTML。
周一自动切到「AI 周报」，周三「开源项目」，周五「装机与工具」，其余日期是综合精选。

产物示例：`output/2026-12-08.html`、`output/2026-12-08.md`、`output/2026-12-08.json`，另有封面 `output/2026-12-08-cover.png`。`output/new.*` 和 `output/new-cover.png` 每次生成后覆盖为最新一期。

同仓库还跑第二条独立流水线——**免费 AI API 清单**，每天更新 `output/ai.html`、`output/ai.md`、`output/ai.json`（详见下文「免费 AI API 清单」一节）。

---

## 它每天做什么

1. **抓**：GitHub Trending、Hacker News、Reddit r/programming、YouTube 技术频道（RSS + 搜索 + 可选字幕）、AI skill / MCP / 工具推荐源（GitHub topic 搜索 + 10 个 AI 工具仓库的 release 更新）、量子位、雷峰网、InfoQ、Solidot、阮一峰、少数派、小众软件、异次元、IT之家、爱范儿、快科技、蓝点网、开源中国、钛媒体、V2EX、极客公园、掘金、博客园、SegmentFault、美团技术团队。
2. **筛**：URL 规范化 + 标题相似度去重，按"源权重 × 热度 × 时效 × 兴趣词 × 国内相关度 × 栏目侧重"打分。候选池至少保留 35% 国内来源，GitHub / AI 工具源最多 3 条，避免整个版面被 GitHub Trending 占满。
3. **写**：把候选喂给任意 OpenAI 兼容接口，要求输出严格 JSON：标题、摘要、导语、5 条正文（160–220 字）、每条一句点评、一条「国内影响」（能不能用、有没有国产替代、价格/网络/中文支持）、结尾互动。周一/周三/周五会带上对应栏目的选题侧重。
4. **核对**：成稿后检查型号、版本、百分比、star 数等硬信息，候选里没有依据的句子会被删掉；GitHub 条目的 star 和新增数直接用接口数据覆盖。可用 `NEWS_STRICT_FACTS=0` 关闭。
5. **润色**：再走一遍 `SKILL.md` 里的「去 AI 味」规范，只改表达、不动事实和链接，删掉二元句式、废话开场、黑话大词、假深刻结尾这类东西。
6. **合规**：自动替换「科学上网/翻墙」等说法，检查广告法极限词、未证实负面断言、政治/金融/医疗高风险词，并在文首标注「AI 辅助生成」。命中项写入 JSON 的 `review_flags`，发布前扫一眼。
7. **配图**：GitHub 项目用官方 OG 卡片图，YouTube 用官方缩略图，下载后压到宽 1080、JPEG q82 再内联为 base64（复制粘贴不丢图，HTML 也不会太大）。
8. **封面与排版**：封面走白色主题——白色纸面 + 极淡品牌色光带与细圆环，主体放右半边；超粗大字标题压在左上并加柔白雾垫底，按整词/短语换行、同一词只用一种颜色，字色从高对比配色里随机（深字白边、蓝字白边等），外加宽描边和软投影保证可读；左上角放放大后的栏目色块，封面图上不放账号名、日期和条数，也不放短线。不用黑底。接口不可用时自动回退程序绘制（同一套白色版式）。HTML 正文全内联样式、白底、卡片上下留间距、左右只留 2px，不显示日期、条数、阅读时长和「阅读原文」，点评与国内影响合并成一条点评，不依赖 `<style>`、class、JS。
9. **兜底**：模型挂了 / 没配 Key → 输出规则摘录稿，并在 JSON 里标记 `degraded`，绝不断更。

## 快速开始（本机）

```bash
pip install -r requirements.txt
copy .env.example .env    # 填 AI_BASE_URL / AI_API_KEY
python main.py
```

只想验证抓取和排版，不花钱：

```bash
python main.py --mock --no-youtube
```

Windows 下也可以直接双击 `run.bat`。

### AI 接口

任意 OpenAI 兼容的 `/chat/completions` 都行，`AI_BASE_URL` 写到 `/v1` 即可：

| 服务商 | AI_BASE_URL | AI_MODEL |
| --- | --- | --- |
| 本项目默认（agnes） | `https://apihub.agnes-ai.com/v1` | `agnes-3.0-flash` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Kimi | `https://api.moonshot.cn/v1` | `kimi-k2-0905-preview` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4.6` |
| OpenRouter | `https://openrouter.ai/api/v1` | `deepseek/deepseek-chat` |

填在 `.env` 里，或者用系统环境变量。`AI_BASE_URL` 直接填完整的 `.../chat/completions` 也可以，程序会自动去掉后缀。

## 部署到 GitHub Actions（每天北京时间 7:00 自动跑）

1. 新建一个仓库（私有公开都行），把本目录推上去。
2. 仓库 **Settings → Secrets and variables → Actions → New repository secret**，加三个：
   - `AI_BASE_URL`
   - `AI_API_KEY`
   - `AI_MODEL`
3. **Actions** 页面启用 workflow，点 `daily-wechat-news` → **Run workflow** 手动跑一次验证。
4. 之后每天北京时间 06:42 起自动运行，正常 07:00 前后出稿；06:42 / 06:57 / 07:12 / 07:27 共排 4 次，前一次成功出稿后，后面的自动跳过。

产物会自动 commit 回仓库的 `output/` 和 `images/`，同时作为 artifact 保留 14 天。

想改时间就改 `.github/workflows/daily.yml` 里的 cron，`timezone` 已设成 `Asia/Shanghai`，cron 里直接写北京时间：

```yaml
- cron: "42 6 * * *"      # 北京时间 06:42 主跑
  timezone: "Asia/Shanghai"
- cron: "27 7 * * *"      # 北京时间 07:27 最后一次补跑
  timezone: "Asia/Shanghai"
```

> **为什么要排 4 次**：GitHub 官方明确说 `schedule` 事件在高峰期会延迟、负载过高时队列里的运行会被直接丢弃，被丢弃的运行不会出现在 Actions 列表里。所以不能只排一个时间点，而是排一个 06:42–07:27 的窗口，每次运行先看 `output/<日期>.md` 是否已存在，有就退出。所有时间点都在 07:30 之前。

## 怎么发到公众号

1. 打开 `output/2026-12-08.html`（浏览器直接打开即可）。
2. `Ctrl+A` 全选 → `Ctrl+C`。
3. 打开公众号后台「图文消息」编辑器，`Ctrl+V` 粘贴。
4. 检查：标题、封面图（后台单独上传）、图片是否完整；然后保存草稿。

因为图片是 base64 内联的，粘贴时会一并带过去；如果个别图片没过去，从 `images/2026-12-08/` 里手动上传即可。
`output/2026-12-08.md` 是同一篇的 Markdown 版，方便复制到其他平台。

## 免费 AI API 清单（ai.html / ai.md / ai.json）

第二条独立产物：只列**免费渠道、实时免费模型**（按上架时间由新到旧），不调用任何大模型。固定输出 `output/ai.html`、`output/ai.md`、`output/ai.json`、`output/ai-cover.png`（文件每次覆盖为最新一期，`ai.json` 里保留最近 14 天记录）。

```bash
python ai_news.py                # 生成最新一期
python ai_news.py --date 2026-12-18
```

Windows 双击 `run-ai.bat`；Actions 是 `.github/workflows/daily-ai.yml`，北京时间 07:45 起跑，07:45 / 08:00 / 08:15 / 08:30 共 4 次补跑，`ai.json` 已是当天日期就跳过。

每期两块：

1. **免费渠道**（自动发现，按国内 / 海外分组）：不写死渠道名单。以 LiteLLM 维护的全量模型价格表为主干，凡是平台下有输入、输出成本均为 0 的对话模型，就把这个平台认定为当期的一条免费渠道；国内平台基本不进这张表，由 `wn/freeai_discover.py` 里的 `CURATED_CHANNELS` 清单兜底，加新渠道只往那里追加一条即可。本地运行时（Ollama 等）、云厂商专属部署（Bedrock / SageMaker / Vertex 等）、付费产品内嵌模型、受监管地区服务、只转发别家模型的编排层会被排除。价格表 12 小时缓存一份到 `.cache/litellm_prices.json`，拉不到就沿用旧缓存；直连失败会依次尝试本地代理。此外模型池的实际来源平台（OpenRouter、魔搭、Vercel、Kilo、OpenCode、AirForce、Pollinations）也会合并进渠道表。每家一行写清「免费方式 + 免费模型 + 免费额度 + 控制台入口」，额度旁附官方出处与核对日期；和上一期 `ai.json` 对比标出本期新出现的渠道。
   额度数字没有统一接口可查，登记在 `wn/freeai_quota.py`：每条带官方文档链接和核对日期（OpenRouter、Vercel、Cohere、OpenCode 等已核对），未登记的平台显示「限速免费，具体额度以控制台为准」，不编造数字。核对日期更新时改 `QUOTA_CHECKED` 并复查对应条目。
2. **免费模型（实时接口）**：并发拉 7 个公开模型列表，筛出免费文本模型后按规范化模型名跨来源合并去重，统一展示：
   - OpenRouter（`https://openrouter.ai/api/v1/models`，prompt / completion 为 0）
   - 魔搭 ModelScope 免费推理 API（`https://api-inference.modelscope.cn/v1/models`，实名注册即可调用）
   - Vercel AI Gateway（`https://ai-gateway.vercel.sh/v1/models`，`type=language` 且 input / output 定价为 0）
   - Kilo Code（`https://api.kilocode.ai/api/openrouter/v1/models`，`isFree=true`）
   - OpenCode Zen（`https://opencode.ai/zen/v1/models`，`type=chat` 且 cost 中所有 price 为 0）
   - AirForce（`https://api.airforce/v1/models`，`tier=free` 的对话模型）
   - Pollinations（`https://text.pollinations.ai/models`，匿名免费档）

   只留「今天就能免费调、且值得推荐」的通用对话模型：总参数低于 20B、名字带 mini / lite / nano / tiny / small 的小档位（`MiniMax` 是品牌名不算，ID 里写明参数够大的以参数为准）、基座续写 / 文本转 SQL / 意图分类 / 评测打分等专用模型、以及看不出出处的匿名代号模型都会筛掉。筛选在 `wn/freeai.py` 的 `must_drop()` 里统一收口。

   合并后按**上架时间**由新到旧排列：页面「近期大参数模型」只展示最近 30 天且参数 ≥ 100B 的模型（ID 里未标参数的按大模型处理），完整清单见 `ai.json`。时间来源：OpenRouter / Kilo 取接口 `created`，魔搭优先取模型 ID 末尾的 MMDD 版本日期（如 `DeepSeek-V4.1-Flash-1214` → 2026-12-14），再取模型页创建时间（`/api/v1/models/{id}` 的 `CreatedTime`），接口 `created` 仅作回退，Vercel 取 `released`，OpenCode 取 `release_date`，AirForce 取官方发布日期（接口 `created` 为请求时间，不可用），Pollinations 接口未提供日期则标「—」；同一模型多来源时取最早日期。标注来源、上架时间、上下文、开源权重、推理、新增；并与上一期 `ai.json` 对比，标出「新增」「下架 / 转收费」。

所有额度、限速与条款以各平台官网控制台为准。

相关文件：`ai_news.py`（入口）、`wn/freeai_discover.py`（从价格表推导免费渠道 + 国内兜底清单）、`wn/freeai_sources.py`（模型池接口地址）、`wn/freeai.py`（多来源模型池、模型筛选、日期修正、合并对比）、`wn/freeai_cover.py`（头图）、`wn/freeai_render.py`（HTML / Markdown）。每次运行生成 `output/ai-cover.png`（1200x630 亮色头图）并内联到 `ai.html` 顶部、作为首图写进 `ai.md`。

## 栏目切换（按星期）

出稿日期决定栏目，不用改配置：

| 星期 | 栏目 | 选题侧重 |
| --- | --- | --- |
| 周一 | AI 周报 | 大模型、Agent、AI 工具、开源模型 |
| 周三 | 开源项目 | GitHub 新项目、重要 release、国产/企业开源 |
| 周五 | 装机与工具 | 系统、硬件、效率工具、免费软件、NAS/软路由 |
| 其他 | 技术精选 | 综合，按影响面和可操作性挑 |

想临时覆盖：

```bash
python main.py --date 2026-12-09 --theme diy   # 强制按装机栏目出稿
python main.py --theme general                 # 强制综合
python main.py --theme auto                    # 默认，按星期
```

栏目只影响候选排序和提示词里的选题侧重，不会硬凑条数；当天某类新闻太少时，模型会从其他分类补。

## 常用参数

```bash
python main.py --date 2026-12-08     # 指定日期
python main.py --mock                # 不调模型
python main.py --no-images           # 不下载配图
python main.py --no-youtube          # 跳过 YouTube
python main.py --no-deai             # 跳过去 AI 味润色
python main.py --theme diy           # 强制栏目：auto/general/ai/opensource/diy
python main.py --top 8 --pool 40     # 8 条正文 / 候选池 40 条
```

## 配置项（环境变量）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `AI_BASE_URL` / `AI_API_KEY` / `AI_MODEL` | — | 必填（缺了会走兜底稿） |
| `AI_TEMPERATURE` | 0.65 | 写稿温度 |
| `AI_MAX_TOKENS` | 4096 | 单次输出上限 |
| `IMAGE_BASE_URL` | `https://apihub.agnes-ai.com/v1` | 封面图接口 |
| `IMAGE_API_KEY` | 同 `AI_API_KEY` | 单独指定图像 Key（可选） |
| `IMAGE_MODEL` | `agnes-image-2.5-flash` | 封面图模型 |
| `IMAGE_TIMEOUT` | 120 | 出图超时（秒） |
| `NEWS_TOP_N` | 5 | 正文条数 |
| `NEWS_CANDIDATE_POOL` | 30 | 送给模型的候选数 |
| `NEWS_MAX_AGE_HOURS` | 48 | 只收最近这些小时的新闻 |
| `NEWS_EMBED_IMAGES` | 1 | 图片内联 base64 |
| `NEWS_DEAI_PASS` | 1 | 成稿后跑一遍去 AI 味润色 |
| `NEWS_STRICT_FACTS` | 1 | 严格核对型号/数字，删掉候选里没有依据的句子 |
| `NEWS_THEME` | 空 | 强制栏目：`auto` / `general` / `ai` / `opensource` / `diy` |
| `YOUTUBE_ENABLED` | 1 | 是否抓 YouTube |
| `YOUTUBE_TRANSCRIPT` | 1 | 是否尝试解析字幕 |
| `YOUTUBE_TRANSCRIPT_LIMIT` | 4 | 最多给几条视频取字幕 |
| `WX_ACCOUNT_NAME` | 柠萌博客 | 公众号名（提示词里用） |

## 去 AI 味

`SKILL.md` 是一份中文「去 AI 味」编辑规范（25 类 AI 味模式 + 公众号专属模式）。程序这样用它：

- 主写作提示词里带一份精简版规范，避免一开始就写成 AI 腔。
- 成稿后再用完整 `SKILL.md` 跑一遍润色，只改表达、不改事实和链接，长度限制在原文 ±20%。
- 直接改 `SKILL.md` 就会生效，不用改代码；不想润色可以设 `NEWS_DEAI_PASS=0` 或加 `--no-deai`。

## 合规与事实核对

- 文首和 Markdown 会带「AI 辅助生成 · 信息来自公开来源」，JSON 里 `aigc: true`。
- `wn/factcheck.py` 会检查型号、版本、百分比、star 等硬信息；严格模式下，含无依据断言的句子会被删掉，删空了就用原文摘要兜底。
- `wn/compliance.py` 会替换「科学上网/翻墙/梯子」和部分营销腔，检查广告法极限词、未经证实的负面断言、政治/金融/医疗高风险词。命中项写入 JSON 的 `review_flags`，不会自动发布。
- 账号定位建议：写「技术资讯/产品观察/工具推荐」，不碰时政、社会、军事、荐股；涉及金融内容时在文末加「不构成投资建议」。
- AI 封面提示词已加 `no maps / no flags / no political symbols / no celebrities`，降低图片合规风险。

## 新闻源与扩展

- RSS 源、分类、权重：`wn/sources.py` 的 `FEEDS`。加一行 `Feed("名字", "rss 地址", "分类", 权重, 条数)` 即可；国内源默认 `domestic=True`，用于候选池的国内占比。
- AI skill / 工具推荐源：`wn/aiskills.py`。上面是 GitHub topic 搜索（MCP、ai-agents、agent-skills、llm-apps、ai-tools），下面是 AI 工具仓库的 release 订阅；会自动跳过最近 3 天已经推荐过的条目。它和别的源一样进候选池，用不用由模型判断。
- YouTube 频道：`wn/youtube.py` 的 `CHANNELS`，用 `@handle` 写，运行时自动解析 channel_id 并缓存到 `.state/`。
- 栏目：`wn/themes.py`。周一/周三/周五的栏目名、分类、关键词和提示词都在这里，改这一个文件就能调栏目。
- 分类固定 8 个（AI、开源/编程、软件/效率、数码/硬件、系统/装机、安全、科技/商业、极客），颜色在 `CATEGORY_COLORS`。
- 想调节"更偏 Java / 更偏装机"，改 `wn/rank.py` 的 `INTERESTS` 关键词和 `SOURCE_WEIGHT`。

## YouTube 说明

- 不下载、不转载视频，只取**标题、简介、官方缩略图**；字幕仅用于生成摘要，不落盘、不进正文。
- 字幕接口对机房 IP 限流很严，失败是常态，代码会静默跳过，不影响其他新闻。
- YouTube 在部分网络（如国内直连）不可达，程序会跳过整源；GitHub Actions 的美区 runner 一般可以正常抓。

## 目录结构

```
main.py                  主刊入口（每天 5 条技术精选）
ai_news.py               免费 AI API 清单入口（不调用模型）
wn/
  config.py              配置加载
  sources.py             RSS 源 / 分类 / 配色
  fetch.py               RSS + GitHub + HN + Reddit
  aiskills.py            AI skill / MCP / 工具推荐源
  youtube.py             YouTube 频道 / 搜索 / 字幕
  rank.py                去重、打分、国内占比、栏目配额
  themes.py              周一 AI / 周三开源 / 周五装机栏目
  ai.py                  提示词、模型调用、JSON 校验、去 AI 味润色
  factcheck.py           型号/版本/数字事实核对
  compliance.py          AI 标识、广告法、敏感表述检查
  style.py               去 AI 味规范加载
  images.py              新闻 OG 图 / 缩略图下载、压缩与内联
  cover.py               封面图：AI 出底图 + 程序绘制兜底
  render.py              公众号 HTML / Markdown / 归档页
  freeai_sources.py      免费 AI API 清单：模型接口 / 免费渠道清单
  freeai.py              免费 AI API 清单：多来源模型池、上架时间修正、合并对比
  freeai_render.py       免费 AI API 清单：HTML / Markdown
  freeai_cover.py        免费 AI API 清单：头图（1200x630）
  common.py              HTTP、清洗、URL 规范化
SKILL.md                 去 AI 味技能（可直接编辑）
output/                  每天文章、new.* 最新副本、ai.html/md/json、封面图与归档页
images/                  当天新闻配图
.github/workflows/daily.yml     主刊（每天北京时间 06:42 起）
.github/workflows/daily-ai.yml  免费 AI API 清单（每天北京时间 07:45 起）
```

## 常见问题

**Q：跑出来是"自动速览"而不是精编稿？**
看日志里的 `[降级]` 行：没配 Key、Key 失效、接口超时都会触发。Actions 上可以在运行日志里搜 `降级`。

**Q：公众号里图片裂了？**
优先用浏览器打开本地 HTML 再复制；确认 `images/日期/` 里有文件。base64 内联在多数编辑器里可正常上传。

**Q：GitHub Actions 定时没跑？**
仓库 60 天无提交会自动停用 schedule；产物每天 commit 正好避免这个问题。另外 fork 的仓库默认不跑 schedule。还有一种常见情况：GitHub 高峰期把队列里的定时运行直接丢了，Actions 列表里查不到，所以本仓库排了 06:42–07:27 共 4 次，前一次成功后续自动跳过。

**Q：一次运行花多少钱？**
30 条候选 ≈ 5k token 输入、1.5k token 输出，用 deepseek-chat 一天不到一分钱。

## 安全

- `账号.txt`、`ai.txt`、`.env`、`.state/` 已在 `.gitignore` 中，不会进仓库。
- GitHub Actions 里密钥只放 Secrets，不写进代码。
- 产出的 HTML 里只保留来源链接，不包含任何凭据。
