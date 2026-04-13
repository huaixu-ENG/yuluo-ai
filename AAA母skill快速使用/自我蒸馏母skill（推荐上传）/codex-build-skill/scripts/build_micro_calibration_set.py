#!/usr/bin/env python3
"""Build short personalized follow-up calibration questions.

The goal is to preserve designed, compact calibration rather than falling back to vague free chat.
"""

from __future__ import annotations

import argparse
from typing import Any

from common import dump_json, load_json


DIMENSION_KEYWORDS = {
    "结构需求": ["structure", "框架", "秩序", "clarify"],
    "不确定耐受": ["ambiguity", "模糊", "试错", "uncertain"],
    "长期主义": ["long-term", "后悔", "future", "长期"],
    "关系边界": ["boundary", "越界", "关系", "信任"],
    "隐私防御": ["privacy", "公开", "暴露", "隐私"],
    "表达直接度": ["direct", "含蓄", "直接", "表达"],
    "风险姿态": ["risk", "失控", "冒险", "保守"],
    "地位敏感": ["status", "体面", "比较", "评价"],
    "新奇驱动": ["novelty", "新鲜", "探索", "刺激"],
    "证据依赖": ["evidence", "验证", "根据", "证据"],
    "行动启动": ["execution", "启动", "推进", "拖延"],
    "情绪调节": ["emotion", "情绪", "波动", "自责"],
    "审美克制": ["aesthetic", "审美", "克制", "留白"],
}


def rank_questions(question_bank: list[dict[str, Any]], uncertain_areas: list[str], contradictions: list[str]) -> list[dict[str, Any]]:
    ranked: list[tuple[int, dict[str, Any]]] = []
    contradiction_text = " ".join(contradictions)
    for q in question_bank:
        score = 0
        text = str(q.get("prompt_cn") or q.get("prompt") or q.get("stem") or "")
        tags = " ".join(q.get("tags", []))
        for area in uncertain_areas:
            if area in text or area in tags:
                score += 5
            for kw in DIMENSION_KEYWORDS.get(area, []):
                if kw.lower() in text.lower() or kw.lower() in tags.lower():
                    score += 2
        for area, kws in DIMENSION_KEYWORDS.items():
            if area in contradiction_text:
                for kw in kws:
                    if kw.lower() in text.lower() or kw.lower() in tags.lower():
                        score += 1
        if q.get("type") in {"scale_5", "tradeoff_ab"}:
            score += 1
        if q.get("anchor"):
            score += 1
        ranked.append((score, q))
    ranked.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [q for score, q in ranked if score > 0]


def fallback_questions() -> list[dict[str, Any]]:
    return [
        {"id": "followup-exec-01", "type": "short_answer", "prompt_cn": "最近一次你明明很想推进，却卡住的任务，主因更像是目标太大、标准太高、情绪精力掉线，还是不确定值不值得？"},
        {"id": "followup-boundary-01", "type": "short_answer", "prompt_cn": "最近一次你明显感觉边界被碰到时，你是先收紧、先解释，还是会直接立边界？"},
        {"id": "followup-risk-01", "type": "short_answer", "prompt_cn": "最近一个你愿意冒险推进的决定，靠的主要是热情、证据、外部机会，还是不甘心？"},
    ]


def normalize_question(q: dict[str, Any]) -> dict[str, Any]:
    prompt_cn = q.get("prompt_cn") or q.get("prompt") or q.get("stem") or ""
    payload = {
        "id": q.get("id"),
        "type": q.get("type", "short_answer"),
        "prompt_cn": prompt_cn,
        "response_hint_cn": q.get("response_hint_cn") or "简短直答即可。若材料已经很清楚，也可只回答最关键的纠偏点。",
        "hint_cn": "简短直答即可。若材料已经很清楚，也可只回答最关键的纠偏点。",
    }
    if q.get("type") == "tradeoff_ab":
        payload["options"] = dict(q.get("options", {}))
        payload["choice_effects"] = dict(q.get("choice_effects", {}))
    if q.get("type") == "short_answer" and q.get("manual_dims"):
        payload["manual_dims"] = list(q["manual_dims"])
    if q.get("tags"):
        payload["tags"] = list(q["tags"])
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persona", required=True)
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-questions", type=int, default=5)
    args = parser.parse_args()

    persona = load_json(args.persona)
    question_bank = load_json(args.question_bank)
    ranked = rank_questions(question_bank, persona.get("uncertain_areas", []), persona.get("contradictions", []))
    chosen = [normalize_question(q) for q in ranked[: args.max_questions]]
    if len(chosen) < 3:
        chosen.extend(fallback_questions()[: max(0, 3 - len(chosen))])
    payload = {
        "version": "1.0",
        "language": "zh-CN",
        "policy": "新增材料后优先发 3-7 道短校准题，而不是泛泛自由聊天。",
        "questions": chosen[: max(3, min(args.max_questions, 7))],
    }
    dump_json(payload, args.out)
    print(f"[OK] wrote {args.out}")


if __name__ == "__main__":
    main()
