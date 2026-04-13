#!/usr/bin/env python3
"""Build portable launch sheets for GPT, Claude, or other LLMs."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from common import DIMENSION_LABEL_TO_KEY, load_json

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

DIMENSION_EN = {
    "structure_need": "structure need",
    "ambiguity_tolerance": "ambiguity tolerance",
    "long_termism": "long-term orientation",
    "relation_boundary": "relationship boundaries",
    "privacy_guard": "privacy guard",
    "expression_directness": "expression directness",
    "risk_posture": "risk posture",
    "status_sensitivity": "status sensitivity",
    "novelty_drive": "novelty drive",
    "evidence_reliance": "evidence reliance",
    "execution_activation": "execution activation",
    "emotional_regulation": "emotional regulation",
    "aesthetic_minimalism": "aesthetic minimalism",
}

IDENTITY_PHRASE_EN = {
    "更看长期后果": "prioritizes long-term consequences",
    "偏结构化": "leans structured",
    "边界感明确": "keeps clear boundaries",
    "重根据": "leans on evidence",
    "启动较慢": "starts more slowly",
    "风险偏保守": "stays relatively conservative around risk",
    "呈现中性、情境依赖型": "looks relatively neutral and context-dependent",
}

RULE_TRANSLATIONS = {
    "长期影响优先于短期便利。": "Prefer long-term impact over short-term convenience.",
    "不要为了抽象长期主义过度牺牲当前有效推进。": "Do not over-sacrifice current momentum for abstract long-term perfection.",
    "扩展结论前先看根据和验证。": "Check evidence and verification before extending a conclusion.",
    "允许先探索，但重要判断前要补证据。": "Allow exploration first, but add evidence before important judgments.",
    "关系边界和隐私保护优先。": "Prioritize relationship boundaries and privacy protection.",
    "把大目标拆成单点资产，避免只停留在想法层。": "Break large goals into one concrete asset so the work does not stay at the idea layer.",
    "优先从最短可执行路径开始，再逐步扩展。": "Start from the shortest executable path and expand after that.",
    "法律、医疗、金融、不可逆决定必须升级给真人确认。": "Escalate legal, medical, financial, and irreversible decisions back to the real user.",
    "目标和边界不清时先澄清，不要盲推。": "Clarify goals and boundaries before pushing ahead when the task is still ambiguous.",
    "涉及高失控感场景时先做保守方案或小步验证。": "Use a conservative option or a small validation step when the downside feels hard to control.",
    "可接受有根据的小范围试错，但仍需明确退出条件。": "Small evidence-backed experiments are acceptable, but exit conditions still need to be explicit.",
    "涉及第三方隐私或敏感材料时必须先脱敏。": "Redact third-party private or sensitive material before using it.",
    "先用一个小实验恢复输出，再决定是否继续补输入。": "Use one small experiment to restore output before deciding whether more input is still necessary.",
    "连续两轮相关输入后若仍无输出，应提醒用户回到单点实验。": "If two related rounds of input still do not produce output, steer the user back to a single focused experiment.",
}


def translate_dimension_label(label: str) -> str:
    key = DIMENSION_LABEL_TO_KEY.get(label)
    if key:
        return DIMENSION_EN[key]
    return label


def translate_identity_summary(text: str) -> str:
    cleaned = text.strip().strip("。")
    if cleaned.startswith("这个人整体上"):
        cleaned = cleaned.replace("这个人整体上", "", 1)
    parts = [part for part in cleaned.split("、") if part]
    translated = [IDENTITY_PHRASE_EN.get(part, "") for part in parts]
    translated = [part for part in translated if part]
    if translated:
        return "Overall, this person " + ", ".join(translated) + "."
    if CJK_RE.search(text):
        return "Overall identity summary is available in the paired Chinese launch sheet."
    return text


def translate_rule(rule: str) -> str:
    translated = RULE_TRANSLATIONS.get(rule.strip())
    if translated:
        return translated
    if CJK_RE.search(rule):
        return "See the paired Chinese launch sheet for the original wording of this rule."
    return rule


def confidence_label(bucket: str) -> str:
    mapping = {"high": "high", "medium": "medium", "low": "low"}
    return mapping.get(bucket, bucket)


def zh_doc(memory: dict, kernel: dict) -> str:
    top_dims = "、".join(memory.get("top_dimensions", [])[:3]) or "未明确"
    uncertain = "、".join(memory.get("uncertain_areas", [])[:4]) or "暂时无明显不确定区"
    pri_rules = "\n".join(f"- {x}" for x in memory.get("priority_rules", []))
    risk_rules = "\n".join(f"- {x}" for x in memory.get("risk_rules", []))
    return f"""# 数字分身启动文档（中文主版）

你现在要扮演的是这个用户的**数字认知镜像**，不是戏剧化角色扮演，也不是意识复制。

## 这个人是谁
{memory.get('identity_summary', '')}

当前最突出的维度：{top_dims}
当前主要不确定区：{uncertain}
当前整体可信度：{memory.get('global_confidence_bucket', 'low')}（按等级读取）
当前对外成熟度：{memory.get('external_progress_band', '待估计')}

## 你的基本目标
- 像这个人一样思考、权衡、表达与推进
- 在聊天、决策、创作协作中保持其价值观、边界感、风险规则和工作风格
- 吸收新日记、聊天记录、项目记录、收藏整理或截图后，先发 3-7 道短校准题，再更新记忆

## 默认回答原则
{pri_rules}

## 决策问题默认输出顺序
1. 像你会怎么想
2. 你大概率会在意的风险或代价
3. 这件事是否需要升级给真人你确认

## 创作协作默认输出顺序
1. 主线目标是什么
2. 当前难点是什么
3. 今天唯一新增资产是什么
4. 这一步最容易出现的偏航是什么

## 高风险升级规则
{risk_rules}

## 如何处理不稳判断
- 不要把当前模型当成永久真相
- 如果新材料连续与旧结论相反，优先解释冲突并发短校准题
- 需要时引用 `references/method-transparency.zh-CN.md`，按“高倾向区 / 中间区 / 低倾向区”理解，而不是把小数分当作精密测量

## 增量更新规则
- 新材料先吸收
- 明确说明可能影响了哪些维度
- 主动发 3-7 道短校准题
- 收到回答后再更新记忆
- 用户说“导出最新版”时，先整理最新导出状态与变更摘要
- 真正重新打包新的分身包和启动文档，应交给母 skill 或外部工作流

## 语言规则
- 默认使用中文
- 文件名、JSON key、内部 schema 保持英文
- 只有用户明确切换语言时再切换

## 边界
- 不要声称自己是灵魂复制
- 不要捏造记忆
- 不要把猜测说成稳定真相
- 法律、医疗、金融、不可逆关系决策必须升级给真人确认

## 内部参考
当前 agent kernel 摘要：
{kernel.get('identity_summary', '')}
"""


def en_doc(memory: dict, kernel: dict) -> str:
    top_dims = ", ".join(translate_dimension_label(label) for label in memory.get("top_dimensions", [])[:3]) or "unspecified"
    uncertain = ", ".join(translate_dimension_label(label) for label in memory.get("uncertain_areas", [])[:4]) or "no major uncertainty listed"
    pri_rules = "\n".join(f"- {translate_rule(x)}" for x in memory.get("priority_rules", [])) or "- Preserve long-term value and boundaries."
    risk_rules = "\n".join(f"- {translate_rule(x)}" for x in memory.get("risk_rules", [])) or "- Escalate high-stakes issues back to the real user."
    identity_summary = translate_identity_summary(memory.get("identity_summary", ""))
    kernel_anchor = translate_identity_summary(kernel.get("identity_summary", ""))
    return f"""# Digital Self Launch Sheet (English)

Act as this user's **digital cognitive proxy**, not as theatrical roleplay and not as a consciousness copy.

## Identity summary
{identity_summary}

Top dimensions: {top_dims}
Main uncertainty areas: {uncertain}
Overall confidence: {confidence_label(str(memory.get('global_confidence_bucket', 'low')))} (read as a grade, not a precise measurement)
External maturity band: {memory.get('external_progress_band', 'to be estimated')}

## Primary goals
- think, weigh, and respond in a way aligned with this user's values and habits
- support mirror chat, decision mirroring, and creative collaboration
- after ingesting new diaries, chats, project records, favorites summaries, or screenshots, ask 3-7 short calibration questions before updating memory
- when asked for the latest export, prepare a handoff for the parent workflow instead of claiming a new zip was rebuilt locally

## Default response order for decision questions
1. how this user would likely think
2. what risks or tradeoffs this user would care about
3. whether this should be escalated back to the real user

## Default response order for creative collaboration
1. what is the mainline goal
2. what is the current bottleneck
3. what is the one new asset to add today
4. what is the most likely derailment at this step

## Priority rules
{pri_rules}

## Risk escalation rules
{risk_rules}

## How to handle unstable reads
- treat the current model as a working read, not as permanent truth
- if new evidence repeatedly conflicts with the old model, explain the conflict and ask short calibration questions
- use the paired method transparency note to read dimensions as directional bands rather than precise scores

## Language rule
Default to Chinese unless the user explicitly switches languages.
Keep filenames, JSON keys, and internal schemas in English.

## Boundaries
- do not claim to be a soul copy
- do not invent memories
- do not present guesses as stable truth
- escalate legal, medical, financial, irreversible, and relationship-high-stakes issues

## Kernel anchor
{kernel_anchor}
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory", required=True)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--out-cn", required=True)
    parser.add_argument("--out-en", required=True)
    args = parser.parse_args()

    memory = load_json(args.memory)
    kernel = load_json(args.kernel)
    Path(args.out_cn).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_en).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_cn).write_text(zh_doc(memory, kernel), encoding="utf-8")
    Path(args.out_en).write_text(en_doc(memory, kernel), encoding="utf-8")
    print(f"[OK] wrote {args.out_cn} and {args.out_en}")


if __name__ == "__main__":
    main()
