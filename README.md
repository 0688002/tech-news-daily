# 技术早八 · 每日技术新闻 → 公众号文章

每天自动从 GitHub Trending、Hacker News、Reddit、YouTube 和十几个中文科技源抓新闻，
用大模型挑出 10 条、写成中文总结，输出一篇**全内联样式、可直接粘贴进微信公众号编辑器**的 HTML。

产物示例：`output/2026-12-08.html`，配图在 `images/2026-12-08/`。

---

## 它每天做什么

1. **抓**：GitHub Trending、Hacker News、Reddit r/programming、YouTube 技术频道（RSS + 搜索 + 可选字幕）、机器之心、InfoQ、Solidot、少数派、小众软件、异次元、IT之家、蓝点网、开源中国、cnBeta、36氪、V2EX。
2. **筛**：URL 规范化 + 标题相似度去重，按"源权重 × 热度 × 时效 × 你的兴趣词（Java / AI / 装机折腾 / 软件工具 / 安全）"打分，再做分类配额，得到 36 条候选。
3. **写**：把候选喂给任意 OpenAI 兼容接口，要求输出严格 JSON：标题、摘要、导语、10 条正文（130–200 字）、每条一句点评、结尾互动。提示词里锁死了分类配比和"至少 1 条 GitHub 项目"。
4. **配图**：GitHub 项目用官方 OG 卡片图，YouTube 用官方缩略图，下载到本地并内联为 base64（复制粘贴不丢图）。
5. **排版**：纸感底色 + 墨黑封面 + 单一橙色强调色，全部 inline style，不依赖 `<style>`、class、JS，兼容公众号编辑器。
6. **兜底**：模型挂了 / 没配 Key → 输出规则摘录稿，并在 JSON 里标记 `degraded`，绝不断更。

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

## 部署到 GitHub Actions（每天 6:45 自动跑，7:30 前出稿）

1. 新建一个仓库（私有公开都行），把本目录推上去。
2. 仓库 **Settings → Secrets and variables → Actions → New repository secret**，加三个：
   - `AI_BASE_URL`
   - `AI_API_KEY`
   - `AI_MODEL`
3. **Actions** 页面启用 workflow，点 `daily-wechat-news` → **Run workflow** 手动跑一次验证。
4. 之后每天 UTC 22:45（北京时间 06:45）自动运行，留 45 分钟给 GitHub 的排队延迟。

产物会自动 commit 回仓库的 `output/` 和 `images/`，同时作为 artifact 保留 14 天。

想改时间就改 `.github/workflows/daily.yml` 里的 cron（**UTC 时间**）：

```yaml
- cron: "45 22 * * *"   # 22:45 UTC = 06:45 CST
```

> GitHub 的定时任务高峰期可能延迟 5–20 分钟，所以没有卡在 7:00，而是提前到 6:45。若某天延迟超过 7:30，可把 cron 再提前到 `15 22 * * *`（06:15）。

## 怎么发到公众号

1. 打开 `output/2026-12-08.html`（浏览器直接打开即可）。
2. `Ctrl+A` 全选 → `Ctrl+C`。
3. 打开公众号后台「图文消息」编辑器，`Ctrl+V` 粘贴。
4. 检查：标题、封面图（后台单独上传）、图片是否完整；然后保存草稿。

因为图片是 base64 内联的，粘贴时会一并带过去；如果个别图片没过去，从 `images/2026-12-08/` 里手动上传即可。
`output/2026-12-08.md` 是同一篇的 Markdown 版，方便复制到其他平台。

## 常用参数

```bash
python main.py --date 2026-12-08     # 指定日期
python main.py --mock                # 不调模型
python main.py --no-images           # 不下载配图
python main.py --no-youtube          # 跳过 YouTube
python main.py --top 8 --pool 40     # 8 条正文 / 候选池 40 条
```

## 配置项（环境变量）

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `AI_BASE_URL` / `AI_API_KEY` / `AI_MODEL` | — | 必填（缺了会走兜底稿） |
| `AI_TEMPERATURE` | 0.65 | 写稿温度 |
| `AI_MAX_TOKENS` | 4096 | 单次输出上限 |
| `NEWS_TOP_N` | 10 | 正文条数 |
| `NEWS_CANDIDATE_POOL` | 36 | 送给模型的候选数 |
| `NEWS_MAX_AGE_HOURS` | 48 | 只收最近这些小时的新闻 |
| `NEWS_EMBED_IMAGES` | 1 | 图片内联 base64 |
| `YOUTUBE_ENABLED` | 1 | 是否抓 YouTube |
| `YOUTUBE_TRANSCRIPT` | 1 | 是否尝试解析字幕 |
| `YOUTUBE_TRANSCRIPT_LIMIT` | 4 | 最多给几条视频取字幕 |
| `WX_ACCOUNT_NAME` | 技术早八 | 公众号名（提示词里用） |

## 新闻源与扩展

- RSS 源、分类、权重：`wn/sources.py` 的 `FEEDS`。加一行 `Feed("名字", "rss 地址", "分类", 权重, 条数)` 即可。
- YouTube 频道：`wn/youtube.py` 的 `CHANNELS`，用 `@handle` 写，运行时自动解析 channel_id 并缓存到 `.state/`。
- 分类固定 8 个（AI、开源/编程、软件/效率、数码/硬件、系统/装机、安全、科技/商业、极客），颜色在 `CATEGORY_COLORS`。
- 想调节"更偏 Java / 更偏装机"，改 `wn/rank.py` 的 `INTERESTS` 关键词和 `SOURCE_WEIGHT`。

## YouTube 说明

- 不下载、不转载视频，只取**标题、简介、官方缩略图**；字幕仅用于生成摘要，不落盘、不进正文。
- 字幕接口对机房 IP 限流很严，失败是常态，代码会静默跳过，不影响其他新闻。
- YouTube 在部分网络（如国内直连）不可达，程序会跳过整源；GitHub Actions 的美区 runner 一般可以正常抓。

## 目录结构

```
main.py                  入口
wn/
  config.py              配置加载
  sources.py             RSS 源 / 分类 / 配色
  fetch.py               RSS + GitHub + HN + Reddit
  youtube.py             YouTube 频道 / 搜索 / 字幕
  rank.py                去重、打分、分类配额
  ai.py                  提示词、模型调用、JSON 校验、兜底稿
  images.py              OG 图 / 缩略图下载与内联
  render.py              公众号 HTML / Markdown / 归档页
  common.py              HTTP、清洗、URL 规范化
output/                  每天的文章（html / md / json）与 index.html
images/                  当天配图
.github/workflows/daily.yml
```

## 常见问题

**Q：跑出来是"自动速览"而不是精编稿？**
看日志里的 `[降级]` 行：没配 Key、Key 失效、接口超时都会触发。Actions 上可以在运行日志里搜 `降级`。

**Q：公众号里图片裂了？**
优先用浏览器打开本地 HTML 再复制；确认 `images/日期/` 里有文件。base64 内联在多数编辑器里可正常上传。

**Q：GitHub Actions 定时没跑？**
仓库 60 天无提交会自动停用 schedule；产物每天 commit 正好避免这个问题。另外 fork 的仓库默认不跑 schedule。

**Q：一次运行花多少钱？**
36 条候选 ≈ 6k token 输入、2k token 输出，用 deepseek-chat 一天不到一分钱。

## 安全

- `账号.txt`、`ai.txt`、`.env`、`.state/` 已在 `.gitignore` 中，不会进仓库。
- GitHub Actions 里密钥只放 Secrets，不写进代码。
- 产出的 HTML 里只保留来源链接，不包含任何凭据。
