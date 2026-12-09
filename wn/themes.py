"""按星期切换栏目：周一 AI 周报、周三开源项目、周五装机/工具/软件。

栏目只影响选题侧重，不改变写作规则。日期按东八区出稿日计算，
所以 GitHub Actions 在 UTC 深夜跑、北京时间早上出稿时，取的也是当天。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    categories: tuple[str, ...]
    keywords: tuple[str, ...]
    prompt: str
    cover_tag: str


GENERAL = Theme(
    key="general",
    name="技术精选",
    categories=(),
    keywords=(),
    prompt="综合选题：按影响面、信息量和可操作性挑，不要求覆盖分类。",
    cover_tag="技术精选",
)

AI_WEEKLY = Theme(
    key="ai",
    name="AI 周报",
    categories=("AI",),
    keywords=(
        "大模型", "模型", "agent", "智能体", "llm", "rag", "推理", "多模态",
        "开源模型", "deepseek", "qwen", "kimi", "glm", "minimax", "通义",
        "豆包", "文心", "混元", "智谱", "mcp",
    ),
    prompt=(
        "周一做 AI 周报：优先大模型、Agent、AI 工具和开源模型的进展；"
        "少选纯硬件、融资和应用层小新闻。"
    ),
    cover_tag="AI 周报",
)

OPEN_SOURCE = Theme(
    key="opensource",
    name="开源项目",
    categories=("开源/编程",),
    keywords=(
        "开源", "github", "项目", "release", "版本", "框架", "库", "mcp",
        "agent", "编译器", "数据库", "中间件", "国产开源", "开源协议",
    ),
    prompt=(
        "周三做开源项目精选：优先 GitHub 新项目、重要 release、国产开源和企业开源；"
        "写清它能干什么、适合谁、怎么上手。"
    ),
    cover_tag="开源项目",
)

DIY = Theme(
    key="diy",
    name="装机与工具",
    categories=("系统/装机", "软件/效率", "数码/硬件", "极客"),
    keywords=(
        "装机", "u盘", "系统", "驱动", "nas", "软路由", "路由器", "迷你主机",
        "显卡", "内存", "硬盘", "散热", "拆机", "工具", "软件", "效率",
        "免费", "插件", "开源软件", "windows", "linux",
    ),
    prompt=(
        "周五做装机/工具/软件专题：优先系统、硬件、效率工具、免费软件、NAS/软路由；"
        "少选纯 AI 论文和融资新闻。"
    ),
    cover_tag="装机与工具",
)

THEMES: tuple[Theme, ...] = (AI_WEEKLY, OPEN_SOURCE, DIY)
THEME_KEYS: tuple[str, ...] = ("auto", "general", "ai", "opensource", "diy")


def theme_for(date_str: str) -> Theme:
    """按出稿日期返回栏目：周一 AI、周三开源、周五装机，其余综合。"""
    try:
        weekday = datetime.strptime(date_str, "%Y-%m-%d").weekday()
    except ValueError:
        return GENERAL
    if weekday == 0:
        return AI_WEEKLY
    if weekday == 2:
        return OPEN_SOURCE
    if weekday == 4:
        return DIY
    return GENERAL


def theme_by_key(key: str) -> Theme | None:
    key = (key or "").strip().lower()
    if key in ("", "auto"):
        return None
    if key == "general":
        return GENERAL
    for theme in THEMES:
        if theme.key == key:
            return theme
    return None
