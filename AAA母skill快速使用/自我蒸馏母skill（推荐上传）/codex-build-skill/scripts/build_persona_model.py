#!/usr/bin/env python3
"""Build a persona model from structured answers and optional evidence hints."""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from statistics import pstdev
from typing import Any, Dict, List

from common import DIMENSIONS, confidence_bucket, dump_json, load_json, map_scale_5, score_to_percent


def apply_scale(question: Dict[str, Any], answer: Dict[str, Any]) -> Dict[str, float]:
    if "normalized_score" in answer:
        normalized = float(answer["normalized_score"])
    else:
        normalized = map_scale_5(answer["scale_value"])
    return {
        dim: normalized * float(weight)
        for dim, weight in question.get("scale_polarity", {}).items()
    }


def apply_tradeoff(question: Dict[str, Any], answer: Dict[str, Any]) -> Dict[str, float]:
    selected = answer.get("selected_option")
    effects = question.get("choice_effects", {}).get(selected, {})
    return {dim: float(value) for dim, value in effects.items()}


def apply_short(answer: Dict[str, Any]) -> Dict[str, float]:
    hints = answer.get("manual_dimension_hints", {})
    if not isinstance(hints, dict):
        return {}
    return {dim: float(value) for dim, value in hints.items()}


def score_answer(question: Dict[str, Any], answer: Dict[str, Any]) -> Dict[str, float]:
    qtype = question.get("type")
    if qtype == "scale_5":
        return apply_scale(question, answer)
    if qtype == "tradeoff_ab":
        return apply_tradeoff(question, answer)
    if qtype == "short_answer":
        return apply_short(answer)
    return {}


def ingest_evidence(evidence: Any) -> List[Dict[str, Any]]:
    if evidence is None:
        return []
    if isinstance(evidence, dict) and "items" in evidence:
        items = evidence["items"]
    elif isinstance(evidence, list):
        items = evidence
    else:
        items = [evidence]
    normalized = []
    for item in items:
        if not isinstance(item, dict):
            continue
        normalized.append(item)
    return normalized


def qualitative_label(dim: str, score: float) -> str:
    meta = DIMENSIONS[dim]
    if score >= 65:
        return meta["high"]
    if score <= 35:
        return meta["low"]
    return "居中、视情境变化"


def contradiction_rules(scores: Dict[str, float]) -> List[str]:
    notes: List[str] = []
    if scores.get("long_termism", 50) >= 65 and scores.get("execution_activation", 50) <= 40:
        notes.append("想得较远，但启动与推进可能慢于想法成熟速度。")
    if scores.get("privacy_guard", 50) >= 65 and scores.get("expression_directness", 50) >= 65:
        notes.append("边界保护很强，但在必要时仍会直接表达，不属于单纯回避型。")
    if scores.get("structure_need", 50) >= 65 and scores.get("ambiguity_tolerance", 50) <= 40:
        notes.append("对结构和确定性要求高，模糊环境容易消耗状态。")
    if scores.get("risk_posture", 50) >= 65 and scores.get("evidence_reliance", 50) >= 65:
        notes.append("不是盲目冒险，更像‘有把握才敢重压’。")
    if scores.get("novelty_drive", 50) >= 65 and scores.get("aesthetic_minimalism", 50) <= 40:
        notes.append("偏好新鲜感与刺激密度，审美可能更丰盛而非极简。")
    if scores.get("status_sensitivity", 50) >= 65 and scores.get("emotional_regulation", 50) <= 40:
        notes.append("外部评价更容易穿透情绪稳定层，需要留意比较与体面压力。")
    return notes


def mode_summaries(scores: Dict[str, float]) -> Dict[str, str]:
    work = []
    work.append("先搭结构再推进" if scores.get("structure_need", 50) >= 55 else "先动手再修正")
    work.append("偏长期" if scores.get("long_termism", 50) >= 55 else "偏即时反馈")
    work.append("主动推进" if scores.get("execution_activation", 50) >= 55 else "需要明确触发")

    relation = []
    relation.append("边界清晰" if scores.get("relation_boundary", 50) >= 55 else "边界较开放")
    relation.append("表达较直接" if scores.get("expression_directness", 50) >= 55 else "表达较含蓄")
    relation.append("公开谨慎" if scores.get("privacy_guard", 50) >= 55 else "公开暴露容忍度较高")

    self_mode = []
    self_mode.append("能消化情绪" if scores.get("emotional_regulation", 50) >= 55 else "易受情绪污染")
    self_mode.append("耐模糊" if scores.get("ambiguity_tolerance", 50) >= 55 else "需要更明确信号")
    self_mode.append("偏探索" if scores.get("novelty_drive", 50) >= 55 else "偏熟悉路径")

    return {
        "work_mode": "、".join(work),
        "relationship_mode": "、".join(relation),
        "self_mode": "、".join(self_mode),
    }


def build_identity_summary(scores: Dict[str, float]) -> str:
    parts = []
    if scores.get("long_termism", 50) >= 60:
        parts.append("更看长期后果")
    if scores.get("structure_need", 50) >= 60:
        parts.append("偏结构化")
    if scores.get("relation_boundary", 50) >= 60:
        parts.append("边界感明确")
    if scores.get("evidence_reliance", 50) >= 60:
        parts.append("重根据")
    if scores.get("execution_activation", 50) <= 40:
        parts.append("启动较慢")
    if scores.get("risk_posture", 50) <= 40:
        parts.append("风险偏保守")
    if not parts:
        parts.append("呈现中性、情境依赖型")
    return "这个人整体上" + "、".join(parts) + "。"


def build_persona_payload(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    evidence: Any = None,
    tier: str = "mid",
) -> Dict[str, Any]:
    evidence_items = ingest_evidence(evidence)
    question_map = {q["id"]: q for q in questions}

    weighted_sum: Dict[str, float] = defaultdict(float)
    weight_total: Dict[str, float] = defaultdict(float)
    evidence_counter: Dict[str, int] = defaultdict(int)
    contributions: Dict[str, List[float]] = defaultdict(list)

    for answer in answers:
        q = question_map.get(answer.get("id"))
        if not q:
            continue
        conf = float(answer.get("confidence", 1.0))
        scored = score_answer(q, answer)
        for dim, value in scored.items():
            weighted_sum[dim] += value * conf
            weight_total[dim] += abs(value) if value != 0 else 1.0 * conf
            contributions[dim].append(value * conf)
            evidence_counter[dim] += 1

    for item in evidence_items:
        base_weight = float(item.get("weight", 0.4))
        for dim, hint in item.get("dimension_hints", {}).items():
            value = float(hint) * 2.0 * base_weight
            weighted_sum[dim] += value
            weight_total[dim] += abs(value) if value != 0 else base_weight
            contributions[dim].append(value)
            evidence_counter[dim] += 1

    scores: Dict[str, float] = {}
    dimension_payload: Dict[str, Dict[str, Any]] = {}
    low_conf_dims: List[str] = []

    for dim in DIMENSIONS:
        if weight_total[dim] == 0:
            mean_score = 0.0
            percent = 50.0
            coverage = 0.0
            consistency = 0.0
        else:
            mean_score = weighted_sum[dim] / weight_total[dim]
            percent = score_to_percent(mean_score)
            coverage = min(1.0, weight_total[dim] / 6.0)
            spread = pstdev(contributions[dim]) if len(contributions[dim]) > 1 else 0.0
            consistency = max(0.0, 1.0 - min(1.0, spread / 2.0))
        confidence = 0.65 * coverage + 0.35 * consistency
        scores[dim] = round(percent, 2)
        dimension_payload[dim] = {
            "label_zh": DIMENSIONS[dim]["zh"],
            "score": round(percent, 2),
            "mean_score": round(mean_score, 3),
            "qualitative_label": qualitative_label(dim, percent),
            "confidence": round(confidence, 3),
            "confidence_bucket": confidence_bucket(confidence),
            "evidence_count": evidence_counter[dim],
        }
        if confidence < 0.55:
            low_conf_dims.append(DIMENSIONS[dim]["zh"])

    global_conf = 0.0
    if dimension_payload:
        global_conf = sum(v["confidence"] for v in dimension_payload.values()) / len(dimension_payload)

    contradictions = contradiction_rules(scores)
    modes = mode_summaries(scores)
    identity_summary = build_identity_summary(scores)

    top_dimensions = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:5]
    bottom_dimensions = sorted(scores.items(), key=lambda kv: kv[1])[:5]

    return {
        "tier": tier,
        "global_confidence": round(global_conf, 3),
        "global_confidence_bucket": confidence_bucket(global_conf),
        "identity_summary": identity_summary,
        "dimensions": dimension_payload,
        "top_dimensions": [
            {"key": key, "label_zh": DIMENSIONS[key]["zh"], "score": round(score, 2)}
            for key, score in top_dimensions
        ],
        "bottom_dimensions": [
            {"key": key, "label_zh": DIMENSIONS[key]["zh"], "score": round(score, 2)}
            for key, score in bottom_dimensions
        ],
        "mode_summaries": modes,
        "contradictions": contradictions,
        "uncertain_areas": low_conf_dims[:6],
        "notes": {
            "question_count": len(answers),
            "evidence_items": len(evidence_items),
            "recommended_external_progress": {
                "low": "10%-20%",
                "mid": "20%-30%",
                "high": "40%-50%",
            }[tier],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--evidence")
    parser.add_argument("--tier", choices=["low", "mid", "high"], default="mid")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    questions = load_json(args.question_bank)
    answers = load_json(args.answers)
    evidence = load_json(args.evidence) if args.evidence else None
    payload = build_persona_payload(questions, answers, evidence=evidence, tier=args.tier)
    dump_json(payload, args.out)


if __name__ == "__main__":
    main()
