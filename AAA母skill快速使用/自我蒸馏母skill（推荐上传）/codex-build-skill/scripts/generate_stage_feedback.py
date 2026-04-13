#!/usr/bin/env python3
"""Generate practical batch-by-batch stage feedback in Chinese markdown."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from build_persona_model import build_persona_payload
from common import DIMENSIONS, load_json

TIER_LABELS = {
    "low": "见己 36 / low",
    "mid": "百镜 108 / mid",
    "high": "九渊 333 / high",
}

NON_DIMENSION_TAGS = {"identity-anchor"}

DIMENSION_IMPLICATIONS: Dict[str, Dict[str, str]] = {
    "structure_need": {
        "high": "说明他更容易在有顺序、步骤和边界的环境里稳定发挥。",
        "low": "说明他更能在开放和即兴里推进，不必等结构完全成形才开始。",
        "mid": "说明他对结构有要求，但不是每次都要先把框架搭满。",
    },
    "ambiguity_tolerance": {
        "high": "说明他在信息不完整时也能先走一小步，不会被模糊感完全卡住。",
        "low": "说明模糊和试错成本会明显消耗他，需要更清楚的信号才能轻松推进。",
        "mid": "说明他对模糊有一定耐受，但边界不清时仍会谨慎。",
    },
    "long_termism": {
        "high": "说明他做判断时会自动把长期代价和后悔成本算进去。",
        "low": "说明他更容易被即时反馈、当前效率或眼前回报牵动。",
        "mid": "说明他会考虑长期，但未必每次都把它放在第一位。",
    },
    "relation_boundary": {
        "high": "说明他会区分角色和距离感，不太愿意把不同关系混在一起。",
        "low": "说明他更容易跨角色流动，也更愿意让关系自然延展。",
        "mid": "说明他有边界意识，但会看对象和情境调整。",
    },
    "privacy_guard": {
        "high": "说明他公开表达时会主动做筛选和保护，不轻易全量暴露自己。",
        "low": "说明他对公开暴露更不敏感，也更愿意让别人看到过程。",
        "mid": "说明他会保护关键部分，但不一定整体都收得很紧。",
    },
    "expression_directness": {
        "high": "说明他在需要表态时更偏直给，不太喜欢过长的缓冲。",
        "low": "说明他更重语气和余地，倾向用更柔和的方式传达判断。",
        "mid": "说明他会看关系和后果决定要不要说得更直接。",
    },
    "risk_posture": {
        "high": "说明他对试错和不确定损失的容忍度更高，敢先压上去看反馈。",
        "low": "说明他更偏先求稳，会先确认底线和退路。",
        "mid": "说明他不是纯保守或纯激进，更像按把握度调整风险。",
    },
    "status_sensitivity": {
        "high": "说明比较、评价和体面感更容易影响他的情绪或判断。",
        "low": "说明外部排序对他的牵引较弱，更容易回到自己的标尺。",
        "mid": "说明外部评价会有影响，但不必然主导行为。",
    },
    "novelty_drive": {
        "high": "说明他会被新鲜刺激、变化感和未知体验持续吸引。",
        "low": "说明他更愿意沿熟悉路径深化，不急着追求新鲜。",
        "mid": "说明他既需要一定变化，也需要稳定锚点。",
    },
    "evidence_reliance": {
        "high": "说明他更愿意先看根据、样本和验证，而不是只凭感觉拍板。",
        "low": "说明他更允许直觉先动，再在过程里补验证。",
        "mid": "说明他会参考证据，但并不排斥经验直觉。",
    },
    "execution_activation": {
        "high": "说明他一旦认定方向，通常比较容易把事情真正推起来。",
        "low": "说明他可能想得并不少，但真正启动仍需要更强触发。",
        "mid": "说明他具备一定启动力，但受情境和摩擦影响较大。",
    },
    "emotional_regulation": {
        "high": "说明情绪出现时，他仍较能把判断和行动稳住。",
        "low": "说明情绪更容易渗进判断或执行，尤其在压力大时。",
        "mid": "说明他能处理一部分情绪，但未必每次都稳得住。",
    },
    "aesthetic_minimalism": {
        "high": "说明他更偏干净、克制和留白式的审美取向。",
        "low": "说明他更偏丰盛、热闹和刺激密度更高的内容。",
        "mid": "说明他的审美会随场景切换，不是单一口味。",
    },
}

OBSERVATION_PROMPTS = {
    "structure_need": "未来 3 天留意一次：当任务突然被打断或顺序被打乱时，你是立刻重排，还是先硬着头皮往前顶？",
    "ambiguity_tolerance": "未来 3 天留意一次：信息不全时，你会先补齐再行动，还是允许自己先试一小步？",
    "long_termism": "未来 3 天留意一次：做一个小决定时，你有没有自动想到几天后或几个月后的后果？",
    "relation_boundary": "未来 3 天留意一次：有人跨过你的边界时，你会当场纠正、后撤，还是先忍一下？",
    "privacy_guard": "未来 3 天留意一次：准备分享一件事时，你会不会先删掉一些太私人的细节？",
    "expression_directness": "未来 3 天留意一次：你要表达不同意见时，是先直说核心，还是先铺垫和缓冲？",
    "risk_posture": "未来 3 天留意一次：面对一个有回报但不稳的机会时，你更先看上行，还是先算损失底线？",
    "status_sensitivity": "未来 3 天留意一次：别人一句评价会不会改变你当天的情绪和自我判断？",
    "novelty_drive": "未来 3 天留意一次：你更想打开新东西试试，还是更愿意回到已知且稳妥的内容？",
    "evidence_reliance": "未来 3 天留意一次：当你准备相信一个判断时，你会主动找根据，还是先凭经验感受做决定？",
    "execution_activation": "未来 3 天留意一次：想到一件该做的事后，你是马上开第一步，还是会先在脑子里转很久？",
    "emotional_regulation": "未来 3 天留意一次：情绪上来时，你还能保持原计划，还是容易整体偏航？",
    "aesthetic_minimalism": "未来 3 天留意一次：你被吸引的内容，更偏克制留白，还是偏丰富刺激？",
}


def tier_batch_key(tier: str) -> str:
    return f"{tier}_batch"


def total_batches(questions: List[Dict[str, Any]], tier: str) -> int:
    batch_key = tier_batch_key(tier)
    return max(int(q.get(batch_key) or 0) for q in questions)


def latest_answered_batch(questions: List[Dict[str, Any]], answers: List[Dict[str, Any]], tier: str) -> int:
    batch_key = tier_batch_key(tier)
    question_map = {q["id"]: q for q in questions}
    answered_batches = [
        int(question_map[answer["id"]].get(batch_key))
        for answer in answers
        if answer.get("id") in question_map and question_map[answer["id"]].get(batch_key)
    ]
    return max(answered_batches, default=0)


def filter_answers_through_batch(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    tier: str,
    through_batch: int,
) -> List[Dict[str, Any]]:
    batch_key = tier_batch_key(tier)
    question_map = {q["id"]: q for q in questions}
    return [
        answer
        for answer in answers
        if answer.get("id") in question_map
        and question_map[answer["id"]].get(batch_key)
        and int(question_map[answer["id"]][batch_key]) <= through_batch
    ]


def implication_text(dim_key: str, score: float) -> str:
    if score >= 65:
        bucket = "high"
    elif score <= 35:
        bucket = "low"
    else:
        bucket = "mid"
    return DIMENSION_IMPLICATIONS[dim_key][bucket]


def uncertainty_reason(item: Dict[str, Any]) -> str:
    evidence_count = int(item["evidence_count"])
    score = float(item["score"])
    confidence = float(item["confidence"])
    if evidence_count <= 1:
        return "目前几乎只靠单一题目或单一材料，样本太薄。"
    if confidence < 0.55 and abs(score - 50.0) >= 12:
        return "方向已经冒出来了，但还缺跨场景证据来确认是不是稳定特质。"
    if confidence < 0.55:
        return "当前线索比较分散，更像受情境影响，先不要急着下标签。"
    return "已经有趋势，但还需要下一轮继续压实。"


def stage_note(current_batch: int, batch_total: int) -> str:
    if current_batch <= 1:
        return "现在还是轮廓期，先看趋势，不把单批结果当成最终定论。"
    if current_batch < batch_total:
        return "稳定倾向已经开始出现，下一批的作用是确认这些信号能不能跨场景成立。"
    return "主体轮廓已经基本成形，接下来更关键的是补反例、补边界条件、做矛盾校准。"


def dimension_tags(questions: List[Dict[str, Any]]) -> List[str]:
    tags: List[str] = []
    for question in questions:
        for tag in question.get("tags", []):
            if tag in DIMENSIONS and tag not in NON_DIMENSION_TAGS:
                tags.append(tag)
    return tags


def probable_signal_keys(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    ranked = sorted(
        dims.items(),
        key=lambda kv: (
            1 if kv[1]["confidence_bucket"] != "low" else 0,
            abs(float(kv[1]["score"]) - 50.0),
            float(kv[1]["confidence"]),
            int(kv[1]["evidence_count"]),
        ),
        reverse=True,
    )
    picked = [key for key, item in ranked if item["confidence_bucket"] != "low" and abs(float(item["score"]) - 50.0) >= 10]
    if len(picked) < 3:
        picked = [key for key, _ in ranked]
    return picked[:3]


def fragile_signal_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines: List[str] = []
    for key, item in sorted(
        dims.items(),
        key=lambda kv: (abs(float(kv[1]["score"]) - 50.0), -float(kv[1]["confidence"])),
        reverse=True,
    ):
        if item["confidence_bucket"] == "low" and abs(float(item["score"]) - 50.0) >= 12:
            lines.append(
                f"- {item['label_zh']}当前方向很显眼，但只有 {item['evidence_count']} 条线索，先不要把它当成已经坐实的核心特征。"
            )
        if len(lines) >= 2:
            break
    return lines


def next_batch_questions(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    tier: str,
    batch: int,
) -> List[Dict[str, Any]]:
    batch_key = tier_batch_key(tier)
    answered_ids = {answer.get("id") for answer in answers}
    batch_questions = [
        q for q in questions
        if q.get(batch_key) == batch and q["id"] not in answered_ids
    ]
    return sorted(batch_questions, key=lambda q: (0 if q.get("anchor") else 1, q["id"]))


def build_next_focus_lines(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    persona: Dict[str, Any],
    tier: str,
    current_batch: int,
    batch_total: int,
) -> List[str]:
    if current_batch >= batch_total:
        return []

    upcoming = next_batch_questions(questions, answers, tier, current_batch + 1)
    if not upcoming:
        return []

    dim_counter = Counter(dimension_tags(upcoming))
    top_dims = [key for key, _ in dim_counter.most_common(3)]
    stage_names = sorted({q.get("stage_name_cn") for q in upcoming if q.get("stage_name_cn")})
    uncertainty_labels = set(persona["uncertain_areas"])
    lines = []
    if stage_names:
        lines.append(f"- 下一批所在关卡：{'、'.join(stage_names)}。")
    if top_dims:
        labels = "、".join(DIMENSIONS[key]["zh"] for key in top_dims)
        lines.append(f"- 下一批会重点继续核对：{labels}。")
        for key in top_dims:
            label = DIMENSIONS[key]["zh"]
            if label in uncertainty_labels:
                lines.append(f"- {label}：当前还缺证据，下一批主要是给它补稳定度。")
            else:
                lines.append(f"- {label}：下一批会判断它是稳定结构，还是只在这批答案里显眼。")
    for prompt in [q.get("prompt_cn") for q in upcoming[:2] if q.get("prompt_cn")]:
        lines.append(f"- 示例题目：{prompt}")
    return lines


def observation_lines(persona: Dict[str, Any], extra_keys: List[str]) -> List[str]:
    keys: List[str] = []
    for key in extra_keys:
        if key in DIMENSIONS and key not in keys:
            keys.append(key)
    for key in persona["dimensions"]:
        item = persona["dimensions"][key]
        if item["confidence_bucket"] == "low" and key not in keys:
            keys.append(key)
    if not keys:
        keys = [key for key, _ in [(item["key"], item["score"]) for item in persona["bottom_dimensions"]]]
    return [f"- {OBSERVATION_PROMPTS[key]}" for key in keys[:2] if key in OBSERVATION_PROMPTS]


def build_markdown(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    evidence: Any,
    tier: str,
    current_batch: int,
) -> str:
    batch_total = total_batches(questions, tier)
    filtered_answers = filter_answers_through_batch(questions, answers, tier, current_batch)
    persona = build_persona_payload(questions, filtered_answers, evidence=evidence, tier=tier)

    lines: List[str] = []
    lines.append(f"# 第 {current_batch}/{batch_total} 批镜像反馈")
    lines.append("")
    lines.append("## 0. 当前进度")
    lines.append(f"- 档位：{TIER_LABELS[tier]}")
    lines.append(f"- 已完成：{len(filtered_answers)} 题（第 {current_batch} 批 / 共 {batch_total} 批）")
    lines.append(
        f"- 当前整体置信度：{persona['global_confidence']:.2f}（{persona['global_confidence_bucket']}）"
    )
    lines.append(f"- 当前判断：{stage_note(current_batch, batch_total)}")
    lines.append("")

    lines.append("## 1. 当前高概率信号")
    for key in probable_signal_keys(persona):
        item = persona["dimensions"][key]
        lines.append(
            f"- {item['label_zh']}：{item['qualitative_label']}。{implication_text(key, float(item['score']))}"
            f"（{item['score']:.1f}/100，置信度 {item['confidence_bucket']}，线索 {item['evidence_count']} 条）"
        )
    lines.append("")

    lines.append("## 2. 当前判断摩擦")
    if persona["contradictions"]:
        for item in persona["contradictions"]:
            lines.append(f"- {item}")
    else:
        lines.append("- 目前还没有很尖锐的结构矛盾，更多是有些维度仍在等下一批确认。")
    for item in fragile_signal_lines(persona):
        lines.append(item)
    lines.append("")

    lines.append("## 3. 还不能下定论的地方")
    uncertain_ranked = sorted(
        persona["dimensions"].items(),
        key=lambda kv: (float(kv[1]["confidence"]), int(kv[1]["evidence_count"]), abs(float(kv[1]["score"]) - 50.0)),
    )
    uncertain_count = 0
    for _, item in uncertain_ranked:
        if item["confidence_bucket"] == "low":
            lines.append(f"- {item['label_zh']}：{uncertainty_reason(item)}")
            uncertain_count += 1
        if uncertain_count >= 4:
            break
    if uncertain_count == 0:
        lines.append("- 当前主要维度都已有基础覆盖，后续重点改为补反例和边界条件。")
    lines.append("")

    if current_batch < batch_total:
        lines.append("## 4. 下一批重点")
        next_focus_lines = build_next_focus_lines(questions, filtered_answers, persona, tier, current_batch, batch_total)
        if next_focus_lines:
            lines.extend(next_focus_lines)
        else:
            lines.append("- 下一批问题尚未生成，但建议优先围绕当前低置信维度继续补例子。")
        upcoming = next_batch_questions(questions, filtered_answers, tier, current_batch + 1)
        extra_keys = [key for key, _ in Counter(dimension_tags(upcoming)).most_common(3)]
    else:
        lines.append("## 4. 收尾校准建议")
        lines.append("- 现在更适合补“这份判断哪里不像我”的反例，而不是再追求更多抽象标签。")
        lines.append("- 优先补两类材料：一个能证明你最像自己的场景，一个能证明你最不像自己的场景。")
        lines.append("- 如果某条判断让你别扭，直接给真实例子，比重新贴一个更好看的标签更有用。")
        extra_keys = [item["key"] for item in persona["bottom_dimensions"][:3]]
    lines.append("")

    lines.append("## 5. 接下来这样使用")
    lines.append("- 下一批继续按第一反应作答，不要为了“更成熟”或“更好看”去修饰自己。")
    lines.append("- 如果你觉得某条判断不准，优先补一个真实反例，系统比起标签更吃具体场景。")
    lines.extend(observation_lines(persona, extra_keys))
    lines.append("")
    lines.append(f"当前镜像摘要：{persona['identity_summary']}")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--tier", choices=["low", "mid", "high"], required=True)
    parser.add_argument("--through-batch", type=int)
    parser.add_argument("--evidence")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    questions = load_json(args.question_bank)
    answers = load_json(args.answers)
    evidence = load_json(args.evidence) if args.evidence else None

    current_batch = args.through_batch or latest_answered_batch(questions, answers, args.tier)
    if current_batch <= 0:
        raise SystemExit("no answered batch found; use --through-batch after providing at least one answered batch")

    markdown = build_markdown(questions, answers, evidence, args.tier, current_batch)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
