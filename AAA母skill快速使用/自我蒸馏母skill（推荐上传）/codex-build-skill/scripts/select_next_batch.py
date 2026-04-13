#!/usr/bin/env python3
"""Select the next question batch with fixed-front and adaptive-back logic."""

from __future__ import annotations

import argparse
from collections import defaultdict
from typing import Any, Dict, Iterable, List

from common import dump_json, load_json, map_scale_5


FIXED_FRONT_LIMITS = {
    "low": 1,
    "mid": 2,
    "high": 3,
}

BATCH_SIZES = {
    "low": 18,
    "mid": 27,
    "high": 37,
}

TIER_KEYS = {
    "low": "low_batch",
    "mid": "mid_batch",
    "high": "high_batch",
}


def infer_batch(questions: List[Dict[str, Any]], tier: str, answers: List[Dict[str, Any]]) -> int:
    logical_batches = [
        int(answer["selected_for_tier_batch"])
        for answer in answers
        if answer.get("selected_for_tier") == tier and answer.get("selected_for_tier_batch")
    ]
    if logical_batches:
        return max(logical_batches) + 1

    batch_key = TIER_KEYS[tier]
    answered_ids = {a.get("id") for a in answers}
    answered_batches = sorted(
        {
            int(question.get(batch_key))
            for question in questions
            if question.get("id") in answered_ids and question.get(batch_key)
        }
    )
    if not answered_batches:
        return 1
    return answered_batches[-1] + 1


def answer_magnitude(question: Dict[str, Any], answer: Dict[str, Any]) -> float:
    qtype = question.get("type")
    if qtype == "scale_5":
        if "scale_value" in answer:
            return abs(map_scale_5(answer["scale_value"]))
        if "normalized_score" in answer:
            return abs(float(answer["normalized_score"]))
        return 0.0
    if qtype == "tradeoff_ab":
        return 2.0 if answer.get("selected_option") in {"A", "B"} else 0.0
    if qtype == "short_answer":
        hints = answer.get("manual_dimension_hints", {})
        if isinstance(hints, dict) and hints:
            return max(abs(float(value)) for value in hints.values())
    return 0.0


def build_focus_tags(questions: List[Dict[str, Any]], answers: List[Dict[str, Any]]) -> Dict[str, float]:
    question_map = {question["id"]: question for question in questions}
    scores: Dict[str, float] = defaultdict(float)
    for answer in answers:
        question = question_map.get(answer.get("id"))
        if not question:
            continue
        magnitude = answer_magnitude(question, answer)
        for tag in question.get("tags", []):
            scores[tag] += magnitude
    return dict(scores)


def weighted_tags(value: Any, default_weight: float) -> Dict[str, float]:
    if isinstance(value, dict):
        return {str(tag): float(weight) for tag, weight in value.items()}
    if isinstance(value, list):
        return {str(tag): default_weight for tag in value}
    return {}


def merge_weights(*maps: Dict[str, float]) -> Dict[str, float]:
    merged: Dict[str, float] = defaultdict(float)
    for weight_map in maps:
        for tag, weight in weight_map.items():
            merged[tag] += float(weight)
    return dict(merged)


def build_priority_weights(
    questions: List[Dict[str, Any]],
    answers: List[Dict[str, Any]],
    evidence_summary: Dict[str, Any],
) -> Dict[str, float]:
    focus = build_focus_tags(questions, answers)
    explicit_focus = weighted_tags(evidence_summary.get("manual_focus_tags"), 2.0)
    priority = weighted_tags(evidence_summary.get("priority_tags"), 1.5)
    evidence_gaps = weighted_tags(evidence_summary.get("evidence_gap_tags"), 1.8)
    unstable = weighted_tags(evidence_summary.get("unstable_tags"), 1.4)
    contradictions = weighted_tags(evidence_summary.get("contradiction_tags"), 1.7)
    return merge_weights(focus, explicit_focus, priority, evidence_gaps, unstable, contradictions)


def stage_priority_map(candidates: Iterable[Dict[str, Any]], tag_weights: Dict[str, float]) -> Dict[str, float]:
    stage_scores: Dict[str, float] = defaultdict(float)
    for question in candidates:
        stage = str(question.get("stage_key", "unknown"))
        score = 0.0
        for tag in question.get("tags", []):
            score += tag_weights.get(str(tag), 0.0)
        stage_scores[stage] += score
    return dict(stage_scores)


def fixed_front_questions(
    questions: List[Dict[str, Any]],
    tier: str,
    batch: int,
    answered_ids: set[str],
) -> List[Dict[str, Any]]:
    batch_key = TIER_KEYS[tier]
    fixed = [
        question
        for question in questions
        if question.get(batch_key) == batch and question["id"] not in answered_ids
    ]
    return sorted(fixed, key=lambda question: (0 if question.get("anchor") else 1, question.get("stage_index", 0), question["id"]))


def adaptive_candidates(
    questions: List[Dict[str, Any]],
    tier: str,
    answered_ids: set[str],
) -> tuple[list[Dict[str, Any]], dict[str, float]]:
    fixed_limit = FIXED_FRONT_LIMITS[tier]
    tier_key = TIER_KEYS[tier]
    candidates: dict[str, tuple[Dict[str, Any], float]] = {}

    def add_from(
        key: str,
        *,
        min_batch: int,
        base_boost: float,
    ) -> None:
        for question in questions:
            batch_value = question.get(key)
            if question["id"] in answered_ids or batch_value is None or int(batch_value) < min_batch:
                continue
            existing = candidates.get(question["id"])
            if existing is None or base_boost > existing[1]:
                candidates[question["id"]] = (question, base_boost)

    add_from(tier_key, min_batch=fixed_limit + 1, base_boost=3.0)
    if tier == "low":
        add_from("mid_batch", min_batch=2, base_boost=1.8)
        add_from("high_batch", min_batch=2, base_boost=1.2)
    elif tier == "mid":
        add_from("high_batch", min_batch=3, base_boost=1.6)

    ordered = [entry[0] for entry in candidates.values()]
    boosts = {question_id: boost for question_id, (_, boost) in candidates.items()}
    return ordered, boosts


def question_score(
    question: Dict[str, Any],
    *,
    tag_weights: Dict[str, float],
    base_boost: float,
    selected_stage_count: int = 0,
) -> float:
    score = base_boost
    for tag in question.get("tags", []):
        score += tag_weights.get(str(tag), 0.0)
    if question.get("type") == "short_answer":
        score += 0.35
    elif question.get("type") == "tradeoff_ab":
        score += 0.2
    if question.get("anchor"):
        score += 0.15
    score -= selected_stage_count * 0.35
    score -= float(question.get("stage_index", 0)) * 0.01
    return score


def adaptive_batch_questions(
    questions: List[Dict[str, Any]],
    tier: str,
    batch: int,
    answered_ids: set[str],
    tag_weights: Dict[str, float],
) -> tuple[list[Dict[str, Any]], list[Dict[str, Any]], list[str]]:
    batch_size = BATCH_SIZES[tier]
    candidates, boosts = adaptive_candidates(questions, tier, answered_ids)
    stage_scores = stage_priority_map(candidates, tag_weights)
    ordered_stages = [
        stage
        for stage, _ in sorted(stage_scores.items(), key=lambda item: item[1], reverse=True)
    ]

    selected: list[Dict[str, Any]] = []
    selected_ids: set[str] = set()
    stage_counts: Dict[str, int] = defaultdict(int)

    stage_seed_target = min(max(3, batch_size // 6), len(ordered_stages))
    for stage in ordered_stages[:stage_seed_target]:
        stage_candidates = [question for question in candidates if question.get("stage_key") == stage and question["id"] not in selected_ids]
        if not stage_candidates:
            continue
        best = max(
            stage_candidates,
            key=lambda question: question_score(
                question,
                tag_weights=tag_weights,
                base_boost=boosts.get(question["id"], 0.0),
                selected_stage_count=0,
            ),
        )
        selected.append(best)
        selected_ids.add(best["id"])
        stage_counts[str(best.get("stage_key", "unknown"))] += 1
        if len(selected) >= batch_size:
            break

    remaining = [question for question in candidates if question["id"] not in selected_ids]
    while len(selected) < batch_size and remaining:
        best = max(
            remaining,
            key=lambda question: question_score(
                question,
                tag_weights=tag_weights,
                base_boost=boosts.get(question["id"], 0.0),
                selected_stage_count=stage_counts[str(question.get("stage_key", "unknown"))],
            ),
        )
        selected.append(best)
        selected_ids.add(best["id"])
        stage_counts[str(best.get("stage_key", "unknown"))] += 1
        remaining = [question for question in remaining if question["id"] != best["id"]]

    selected_ids = {question["id"] for question in selected}
    followups = [
        question
        for question in sorted(
            candidates,
            key=lambda question: question_score(
                question,
                tag_weights=tag_weights,
                base_boost=boosts.get(question["id"], 0.0),
                selected_stage_count=stage_counts[str(question.get("stage_key", "unknown"))],
            ),
            reverse=True,
        )
        if question["id"] not in selected_ids
    ][:3]

    annotated: list[Dict[str, Any]] = []
    for question in selected:
        payload = dict(question)
        payload["selected_for_tier"] = tier
        payload["selected_for_tier_batch"] = batch
        payload["selection_mode"] = "adaptive"
        payload["selection_reason"] = "adaptive_back_batch"
        annotated.append(payload)

    notes = [
        "fixed-front batches build a stable baseline before any deeper branching",
        "adaptive-back batches select from a larger candidate pool using prior signals, evidence gaps, and stage diversity",
    ]
    return annotated, followups, notes


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--tier", choices=["low", "mid", "high"], required=True)
    parser.add_argument("--answers")
    parser.add_argument("--batch", type=int)
    parser.add_argument("--evidence-summary")
    parser.add_argument("--out")
    args = parser.parse_args()

    questions = load_json(args.question_bank)
    answers = load_json(args.answers) if args.answers else []
    evidence_summary = load_json(args.evidence_summary) if args.evidence_summary else {}
    answered_ids = {answer.get("id") for answer in answers}
    batch = args.batch or infer_batch(questions, args.tier, answers)

    fixed_limit = FIXED_FRONT_LIMITS[args.tier]
    tag_weights = build_priority_weights(questions, answers, evidence_summary)
    top_focus = [
        tag
        for tag, _ in sorted(tag_weights.items(), key=lambda item: item[1], reverse=True)[:8]
    ]

    if batch <= fixed_limit:
        selected = []
        for question in fixed_front_questions(questions, args.tier, batch, answered_ids):
            payload = dict(question)
            payload["selected_for_tier"] = args.tier
            payload["selected_for_tier_batch"] = batch
            payload["selection_mode"] = "fixed"
            payload["selection_reason"] = "fixed_front_batch"
            selected.append(payload)
        followups: list[Dict[str, Any]] = []
        notes = [
            "this batch is part of the fixed-front baseline",
            "finish the baseline before concentrated material intake and adaptive deepening",
        ]
        selection_mode = "fixed_front"
    else:
        selected, followups, notes = adaptive_batch_questions(
            questions,
            args.tier,
            batch,
            answered_ids,
            tag_weights,
        )
        selection_mode = "adaptive_back"

    result = {
        "tier": args.tier,
        "batch": batch,
        "selection_mode": selection_mode,
        "fixed_front_batch_limit": fixed_limit,
        "focus_tags": top_focus,
        "main_batch": selected,
        "suggested_followups": followups,
        "next_default_action_after_tier": "collect_materials_then_calibrate",
        "notes": notes,
    }

    if args.out:
        dump_json(result, args.out)
    else:
        import json

        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
