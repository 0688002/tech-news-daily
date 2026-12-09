"""新闻源清单。想加源只改这里。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Feed:
    name: str
    url: str
    category: str
    weight: float = 1.0
    limit: int = 10
    domestic: bool = True


# 分类统一到下面这组，渲染时按分类上色
CATEGORIES = (
    "AI",
    "开源/编程",
    "软件/效率",
    "数码/硬件",
    "系统/装机",
    "安全",
    "科技/商业",
    "极客",
)

CATEGORY_COLORS = {
    "AI": "#6d4aff",
    "开源/编程": "#0b7285",
    "软件/效率": "#2b8a3e",
    "数码/硬件": "#c2410c",
    "系统/装机": "#a16207",
    "安全": "#b91c1c",
    "科技/商业": "#1d4ed8",
    "极客": "#495057",
}

FEEDS: tuple[Feed, ...] = (
    # AI
    Feed("量子位", "https://www.qbitai.com/feed", "AI", 1.15, 10),
    Feed("雷峰网", "https://www.leiphone.com/feed", "AI", 1.00, 8),
    # 编程 / 后端 / Java
    Feed("InfoQ 中文", "https://www.infoq.cn/feed", "开源/编程", 1.15, 10),
    Feed("开源中国", "https://www.oschina.net/news/rss", "开源/编程", 1.05, 12),
    # 极客 / 技术宅
    Feed("Solidot", "https://www.solidot.org/index.rss", "极客", 1.10, 10),
    Feed("阮一峰的网络日志", "https://www.ruanyifeng.com/blog/atom.xml", "极客", 1.05, 5),
    Feed("V2EX", "https://www.v2ex.com/index.xml", "极客", 0.95, 8),
    # 软件推荐 / 效率工具
    Feed("少数派", "https://sspai.com/feed", "软件/效率", 1.10, 10),
    Feed("小众软件", "https://www.appinn.com/feed/", "软件/效率", 1.05, 10),
    Feed("异次元软件", "https://www.iplaysoft.com/feed", "软件/效率", 1.00, 8),
    # 数码 / 装机 / 系统折腾
    Feed("IT之家", "https://www.ithome.com/rss/", "数码/硬件", 1.05, 10),
    Feed("爱范儿", "https://www.ifanr.com/feed", "数码/硬件", 1.00, 8),
    Feed("快科技", "https://rss.mydrivers.com/rss.aspx?Tid=1", "数码/硬件", 1.00, 10),
    Feed("蓝点网", "https://www.landiannews.com/feed", "系统/装机", 1.00, 8),
    # 商业视角
    Feed("钛媒体", "https://www.tmtpost.com/rss.xml", "科技/商业", 0.95, 6),
    # 国内科技媒体 / 社区 / 大厂技术博客（只用实测可用的 RSS）
    Feed("极客公园", "https://www.geekpark.net/rss", "数码/硬件", 1.00, 8),
    Feed("掘金", "https://juejin.cn/rss", "开源/编程", 1.00, 10),
    Feed("博客园", "https://feed.cnblogs.com/blog/sitehome/rss", "开源/编程", 0.95, 10),
    Feed("SegmentFault", "https://segmentfault.com/feeds", "开源/编程", 0.95, 8),
    Feed("美团技术团队", "https://tech.meituan.com/feed/", "开源/编程", 1.10, 6),
)

# 无 RSS 的源，单独抓
GITHUB_TRENDING = "https://github.com/trending?since=daily"
HN_TOP = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM = "https://hacker-news.firebaseio.com/v0/item/{}.json"
REDDIT_JSON = "https://www.reddit.com/r/programming/top.json?t=day&limit=50"
REDDIT_RSS = "https://www.reddit.com/r/programming/.rss"
