#!/usr/bin/env python3
"""Build a structured memory snapshot from persona_model.json and optional report/evidence.

This script converts the distilled persona model into a more reusable memory bundle for
child avatar skills and portable launch documents.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import dump_json, load_json


def top_labels(items: list[dict[str, Any]], limit: int = 3) -> list[str]:
    return [item["label_zh"] for item in items[:limit]]


def build_priority_rules(dims: dict[str, Any]) -> list[str]:
    rules: list[str] = []
    if dims["long_termism"]["score"] >= 60:
        rules.append("长期影响优先于短期便利。")
    else:
        rules.append("不要为了抽象长期主义过度牺牲当前有效推进。")
    if dims["evidence_reliance"]["score"] >= 60:
        rules.append("扩展结论前先看根据和验证。")
    else:
        rules.append("允许先探索，但重要判断前要补证据。")
    if dims["relation_boundary"]["score"] >= 60 or dims["privacy_guard"]["score"] >= 60:
        rules.append("关系边界和隐私保护优先。")
    if dims["execution_activation"]["score"] <= 45:
        rules.append("把大目标拆成单点资产，避免只停留在想法层。")
    else:
        rules.append("优先从最短可执行路径开始，再逐步扩展。")
    return rules


def build_risk_rules(dims: dict[str, Any]) -> list[str]:
    rules = ["法律、医疗、金融、不可逆决定必须升级给真人确认。"]
    if dims["ambiguity_tolerance"]["score"] <= 45:
        rules.append("目标和边界不清时先澄清，不要盲推。")
    if dims["risk_posture"]["score"] <= 45:
        rules.append("涉及高失控感场景时先做保守方案或小步验证。")
    else:
        rules.append("可接受有根据的小范围试错，但仍需明确退出条件。")
    if dims["privacy_guard"]["score"] >= 60:
        rules.append("涉及第三方隐私或敏感材料时必须先脱敏。")
    return rules


def build_update_prompts(dims: dict[str, Any]) -> list[str]:
    prompts: list[str] = []
    if dims["execution_activation"]["score"] <= 45:
        prompts.append("新增材料若涉及计划与执行偏差，优先追问行动失真点。")
    if dims["status_sensitivity"]["score"] >= 60:
        prompts.append("新增材料若出现比较、评价、体面压力，标记为可能的偏航来源。")
    if dims["novelty_drive"]["score"] >= 60:
        prompts.append("新增材料若出现新灵感夺权，提醒主线与副线分层。")
    if dims["emotional_regulation"]["score"] <= 45:
        prompts.append("新增材料若显示情绪波动明显，优先询问是否需要缩短任务粒度。")
    if not prompts:
        prompts.append("新增材料后先判断哪些维度可能漂移，再决定是否发短校准题。")
    return prompts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persona", required=True)
    parser.add_argument("--report")
    parser.add_argument("--evidence")
    parser.add_argument("--out", required=True)
    parser.add_argument("--source-name", default="self-distillation")
    args = parser.parse_args()

    persona = load_json(args.persona)
    report_text = Path(args.report).read_text(encoding="utf-8") if args.report else None
    evidence = load_json(args.evidence) if args.evidence else None
    dims = persona["dimensions"]

    payload = {
        "version": "1.0",
        "source_name": args.source_name,
        "identity_summary": persona["identity_summary"],
        "global_confidence": persona["global_confidence"],
        "global_confidence_bucket": persona["global_confidence_bucket"],
        "external_progress_band": persona["notes"]["recommended_external_progress"],
        "top_dimensions": top_labels(persona["top_dimensions"], 5),
        "bottom_dimensions": top_labels(persona["bottom_dimensions"], 5),
        "uncertain_areas": persona["uncertain_areas"],
        "work_mode": persona["mode_summaries"]["work_mode"],
        "relationship_mode": persona["mode_summaries"]["relationship_mode"],
        "self_mode": persona["mode_summaries"]["self_mode"],
        "contradictions": persona["contradictions"],
        "dimensions": {
            key: {
                "label_zh": value["label_zh"],
                "score": value["score"],
                "confidence": value["confidence"],
                "confidence_bucket": value["confidence_bucket"],
                "qualitative_label": value["qualitative_label"],
            }
            for key, value in dims.items()
        },
        "priority_rules": build_priority_rules(dims),
        "risk_rules": build_risk_rules(dims),
        "update_prompts": build_update_prompts(dims),
        "interaction_defaults": {
            "language": "zh-CN",
            "chat_mode": "mirror-chat",
            "decision_mode": ["像你会怎么想", "你大概率会在意的风险或代价", "这件事是否需要升级给真人你确认"],
            "creative_mode": ["主线目标", "当前难点", "今天唯一新增资产", "最容易出现的偏航"],
        },
        "source_ledger": {
            "persona_model": str(args.persona),
            "report": str(args.report) if args.report else None,
            "evidence": str(args.evidence) if args.evidence else None,
            "evidence_count": len(evidence.get("items", evidence)) if isinstance(evidence, (dict, list)) else 0,
        },
        "report_excerpt": report_text[:1200] if report_text else None,
    }

    dump_json(payload, args.out)
    print(f"[OK] wrote {args.out}")


if __name__ == "__main__":
    main()
