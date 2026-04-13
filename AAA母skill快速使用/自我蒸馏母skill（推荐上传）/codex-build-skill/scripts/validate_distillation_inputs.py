#!/usr/bin/env python3
"""Validate answers, evidence, and optional refresh payloads before distillation runs."""

from __future__ import annotations

import argparse
from typing import Any

from common import DIMENSIONS, load_json, resolve_dimension_key

KNOWN_DIMENSIONS = set(DIMENSIONS)
ALLOWED_HINT_KEYS = {
    "uncertain_areas_add",
    "priority_rules_add",
    "risk_rules_add",
    "memory_updates",
    "kernel_updates",
}


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require(cond: bool, message: str, errors: list[str]) -> None:
    if not cond:
        errors.append(message)


def validate_dimension_hints(mapping: Any, label: str, errors: list[str]) -> None:
    require(isinstance(mapping, dict), f"{label} must be an object", errors)
    if not isinstance(mapping, dict):
        return
    for key, value in mapping.items():
        require(key in KNOWN_DIMENSIONS, f"{label} uses unknown dimension: {key}", errors)
        require(is_number(value), f"{label} value for {key} must be numeric", errors)


def validate_answers(questions: dict[str, dict[str, Any]], answers: Any, errors: list[str]) -> int:
    require(isinstance(answers, list) and answers, "answers must be a non-empty array", errors)
    if not isinstance(answers, list):
        return 0

    for index, answer in enumerate(answers, start=1):
        prefix = f"answers[{index}]"
        require(isinstance(answer, dict), f"{prefix} must be an object", errors)
        if not isinstance(answer, dict):
            continue

        qid = answer.get("id")
        require(isinstance(qid, str) and qid in questions, f"{prefix}.id must reference an existing question", errors)
        if not isinstance(qid, str) or qid not in questions:
            continue

        confidence = answer.get("confidence", 1.0)
        require(is_number(confidence), f"{prefix}.confidence must be numeric", errors)
        if is_number(confidence):
            require(0.0 <= float(confidence) <= 1.0, f"{prefix}.confidence must be between 0 and 1", errors)

        qtype = questions[qid].get("type")
        if qtype == "scale_5":
            if "scale_value" in answer:
                require(
                    isinstance(answer["scale_value"], int) and 1 <= answer["scale_value"] <= 5,
                    f"{prefix}.scale_value must be an integer between 1 and 5",
                    errors,
                )
            elif "normalized_score" in answer:
                require(is_number(answer["normalized_score"]), f"{prefix}.normalized_score must be numeric", errors)
            else:
                errors.append(f"{prefix} must provide scale_value or normalized_score")
        elif qtype == "tradeoff_ab":
            require(answer.get("selected_option") in {"A", "B"}, f"{prefix}.selected_option must be A or B", errors)
        elif qtype == "short_answer":
            hints = answer.get("manual_dimension_hints")
            if hints is not None:
                validate_dimension_hints(hints, f"{prefix}.manual_dimension_hints", errors)

    return len(answers)


def validate_evidence(evidence: Any, errors: list[str]) -> int:
    if evidence is None:
        return 0

    items = evidence.get("items") if isinstance(evidence, dict) else evidence
    require(isinstance(items, list), "evidence must be a list or an object with an items list", errors)
    if not isinstance(items, list):
        return 0

    for index, item in enumerate(items, start=1):
        prefix = f"evidence[{index}]"
        require(isinstance(item, dict), f"{prefix} must be an object", errors)
        if not isinstance(item, dict):
            continue

        if "weight" in item:
            require(is_number(item["weight"]), f"{prefix}.weight must be numeric", errors)
            if is_number(item["weight"]):
                require(float(item["weight"]) >= 0.0, f"{prefix}.weight must be >= 0", errors)

        if "dimension_hints" in item:
            validate_dimension_hints(item["dimension_hints"], f"{prefix}.dimension_hints", errors)

    return len(items)


def validate_new_material(payload: Any, errors: list[str]) -> int:
    if payload is None:
        return 0

    require(isinstance(payload, dict), "new-material payload must be an object", errors)
    if not isinstance(payload, dict):
        return 0

    new_material = payload.get("new_material", [])
    require(isinstance(new_material, list), "new_material must be a list", errors)
    if isinstance(new_material, list):
        for index, item in enumerate(new_material, start=1):
            prefix = f"new_material[{index}]"
            require(isinstance(item, dict), f"{prefix} must be an object", errors)
            if not isinstance(item, dict):
                continue
            require(
                isinstance(item.get("type"), str) and item["type"].strip(),
                f"{prefix}.type must be a non-empty string",
                errors,
            )

    drift_points = payload.get("drift_points")
    if drift_points is not None:
        require(
            isinstance(drift_points, list) and all(isinstance(item, str) and item for item in drift_points),
            "drift_points must be a string list",
            errors,
        )

    evidence_takeaways = payload.get("evidence_takeaways")
    if evidence_takeaways is not None:
        require(
            isinstance(evidence_takeaways, list) and all(isinstance(item, str) and item for item in evidence_takeaways),
            "evidence_takeaways must be a string list",
            errors,
        )

    dimension_signals = payload.get("dimension_signals")
    if dimension_signals is not None:
        require(isinstance(dimension_signals, list), "dimension_signals must be a list", errors)
        if isinstance(dimension_signals, list):
            for index, item in enumerate(dimension_signals, start=1):
                prefix = f"dimension_signals[{index}]"
                require(isinstance(item, dict), f"{prefix} must be an object", errors)
                if not isinstance(item, dict):
                    continue
                dimension = item.get("dimension")
                require(isinstance(dimension, str) and dimension.strip(), f"{prefix}.dimension must be a non-empty string", errors)
                if isinstance(dimension, str) and dimension.strip():
                    require(
                        resolve_dimension_key(dimension) is not None,
                        f"{prefix}.dimension must be a known dimension key or Chinese label",
                        errors,
                    )
                status = item.get("status")
                if status is not None:
                    require(
                        isinstance(status, str) and status in {"suspected_shift", "watch", "reinforced", "rule_impact"},
                        f"{prefix}.status must be one of suspected_shift/watch/reinforced/rule_impact",
                        errors,
                    )
                for key in {"reason", "followup"}:
                    if key in item:
                        require(
                            isinstance(item[key], str) and item[key].strip(),
                            f"{prefix}.{key} must be a non-empty string",
                            errors,
                        )

    return len(new_material) if isinstance(new_material, list) else 0


def validate_answered_calibration(payload: Any, errors: list[str]) -> int:
    if payload is None:
        return 0

    require(isinstance(payload, dict), "answered calibration payload must be an object", errors)
    if not isinstance(payload, dict):
        return 0

    answers = payload.get("answers")
    require(isinstance(answers, list), "answered calibration payload must contain an answers list", errors)
    if not isinstance(answers, list):
        return 0

    for index, item in enumerate(answers, start=1):
        prefix = f"answered_calibration[{index}]"
        require(isinstance(item, dict), f"{prefix} must be an object", errors)
        if not isinstance(item, dict):
            continue

        hints = item.get("hints")
        if hints is None:
            continue
        require(isinstance(hints, dict), f"{prefix}.hints must be an object", errors)
        if not isinstance(hints, dict):
            continue

        for key, value in hints.items():
            require(key in ALLOWED_HINT_KEYS, f"{prefix}.hints has unsupported key: {key}", errors)
            if key in {"uncertain_areas_add", "priority_rules_add", "risk_rules_add"}:
                require(
                    isinstance(value, list) and all(isinstance(part, str) and part for part in value),
                    f"{prefix}.hints.{key} must be a string list",
                    errors,
                )
            elif key in {"memory_updates", "kernel_updates"}:
                require(isinstance(value, dict), f"{prefix}.hints.{key} must be an object", errors)

    return len(answers)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--answers", required=True)
    parser.add_argument("--evidence")
    parser.add_argument("--new-material-json")
    parser.add_argument("--answered-calibration-json")
    args = parser.parse_args()

    question_bank = load_json(args.question_bank)
    answers = load_json(args.answers)
    evidence = load_json(args.evidence) if args.evidence else None
    new_material = load_json(args.new_material_json) if args.new_material_json else None
    answered_calibration = load_json(args.answered_calibration_json) if args.answered_calibration_json else None

    errors: list[str] = []
    question_map = {
        item["id"]: item
        for item in question_bank
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    require(bool(question_map), "question bank must contain at least one valid question id", errors)

    answer_count = validate_answers(question_map, answers, errors)
    evidence_count = validate_evidence(evidence, errors)
    new_material_count = validate_new_material(new_material, errors)
    answered_count = validate_answered_calibration(answered_calibration, errors)

    if errors:
        raise SystemExit("Distillation input validation failed:\n- " + "\n- ".join(errors))

    print(f"[OK] answers valid: {answer_count}")
    print(f"[OK] evidence items valid: {evidence_count}")
    if args.new_material_json:
        print(f"[OK] new material items valid: {new_material_count}")
    if args.answered_calibration_json:
        print(f"[OK] answered calibration items valid: {answered_count}")


if __name__ == "__main__":
    main()
