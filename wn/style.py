"""去 AI 味写作规范：主写作给精简版，润色环节用完整 SKILL.md。"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_CANDIDATES = (ROOT / "SKILL.md", ROOT / "prompts" / "style.md")

BRIEF_RULES = """写作风格（这部分比结构更重要）：
- 第一句就说事。不写"随着…的发展""在当今时代""让我们聊聊"这类开场。
- 不用"不是 X，而是 Y"的二元句式；不写"很多人不知道的是""真正的关键在于"。
- 禁用黑话大词：赋能、抓手、闭环、颗粒度、底层逻辑、顶层设计、方法论、痛点、护城河、降维打击、沉淀、打通、组合拳。
- 不堆排比，不用"未来已来""让我们一起拥抱变化""共勉"结尾，不编"效率提升 300%"这类空洞数字。
- 具体 > 抽象，短句 > 长句，主动 > 被动。用具体动作和数字，不用形容词撑场面。
- 不用"某种程度上""可以说""不难发现"这类软化词，不用 emoji 撒花。
- 段落自然推进，不要为了整齐硬切成"第一、第二、第三"。"""


def load_skill(limit: int = 8000) -> str:
    """读取项目里的去 AI 味技能文档，去掉 YAML front matter。"""
    for path in SKILL_CANDIDATES:
        if not path.exists():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            continue
        text = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)
        return text[:limit]
    return ""


def has_skill() -> bool:
    return any(p.exists() for p in SKILL_CANDIDATES)
