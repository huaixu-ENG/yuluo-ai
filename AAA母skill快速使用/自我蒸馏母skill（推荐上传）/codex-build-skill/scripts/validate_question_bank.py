#!/usr/bin/env python3
"""Validate question_bank.json structure before distillation runs."""

from __future__ import annotations

import argparse
from typing import Any

from common import DIMENSIONS, load_json

ALLOWED_TYPES = {"scale_5", "tradeoff_ab", "short_answer"}
KNOWN_DIMENSIONS = set(DIMENSIONS)


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require(cond: bool, message: str, errors: list[str]) -> None:
    if not cond:
        errors.append(message)


def validate_dimension_mapping(mapping: Any, label: str, errors: list[str]) -> None:
    require(isinstance(mapping, dict) and mapping, f"{label} must be a non-empty object", errors)
    if not isinstance(mapping, dict):
        return
    for key, value in mapping.items():
        require(key in KNOWN_DIMENSIONS, f"{label} uses unknown dimension: {key}", errors)
        require(is_number(value), f"{label} value for {key} must be numeric", errors)


def validate_question_bank(questions: Any) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    stats = {"questions": 0, "anchors": 0}

    require(isinstance(questions, list) and questions, "question bank must be a non-empty array", errors)
    if not isinstance(questions, list):
        return errors, stats

    seen_ids: set[str] = set()
    for index, question in enumerate(questions, start=1):
        prefix = f"question[{index}]"
        require(isinstance(question, dict), f"{prefix} must be an object", errors)
        if not isinstance(question, dict):
            continue

        qid = question.get("id")
        qtype = question.get("type")
        prompt = question.get("prompt_cn") or question.get("prompt") or question.get("stem")

        require(isinstance(qid, str) and qid.strip(), f"{prefix}.id must be a non-empty string", errors)
        if isinstance(qid, str) and qid.strip():
            require(qid not in seen_ids, f"duplicate question id: {qid}", errors)
            seen_ids.add(qid)

        require(qtype in ALLOWED_TYPES, f"{prefix}.type must be one of {sorted(ALLOWED_TYPES)}", errors)
        require(isinstance(prompt, str) and prompt.strip(), f"{prefix} must have a prompt field", errors)
        require(
            isinstance(question.get("stage_index"), int) and question["stage_index"] >= 1,
            f"{prefix}.stage_index must be a positive integer",
            errors,
        )
        require(
            isinstance(question.get("tags"), list) and all(isinstance(tag, str) and tag for tag in question["tags"]),
            f"{prefix}.tags must be a non-empty string list",
            errors,
        )

        for batch_key in ("low_batch", "mid_batch", "high_batch"):
            batch_value = question.get(batch_key)
            if batch_value is not None:
                require(
                    isinstance(batch_value, int) and batch_value >= 1,
                    f"{prefix}.{batch_key} must be null or a positive integer",
                    errors,
                )

        if question.get("anchor") is True:
            stats["anchors"] += 1
        elif question.get("anchor") not in {False, None}:
            errors.append(f"{prefix}.anchor must be true, false, or omitted")

        if qtype == "scale_5":
            validate_dimension_mapping(question.get("scale_polarity"), f"{prefix}.scale_polarity", errors)
        elif qtype == "tradeoff_ab":
            options = question.get("options")
            require(isinstance(options, dict), f"{prefix}.options must be an object", errors)
            if isinstance(options, dict):
                for option_key in ("A", "B"):
                    require(
                        isinstance(options.get(option_key), str) and options[option_key].strip(),
                        f"{prefix}.options.{option_key} must be a non-empty string",
                        errors,
                    )

            effects = question.get("choice_effects")
            require(isinstance(effects, dict) and effects, f"{prefix}.choice_effects must be a non-empty object", errors)
            if isinstance(effects, dict):
                for option_key, mapping in effects.items():
                    require(option_key in {"A", "B"}, f"{prefix}.choice_effects has invalid option key: {option_key}", errors)
                    validate_dimension_mapping(mapping, f"{prefix}.choice_effects.{option_key}", errors)
        elif qtype == "short_answer":
            manual_dims = question.get("manual_dims")
            if manual_dims is not None:
                require(
                    isinstance(manual_dims, list) and all(isinstance(dim, str) and dim in KNOWN_DIMENSIONS for dim in manual_dims),
                    f"{prefix}.manual_dims must contain only known dimension keys",
                    errors,
                )

    stats["questions"] = len(questions)
    return errors, stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    args = parser.parse_args()

    questions = load_json(args.question_bank)
    errors, stats = validate_question_bank(questions)
    if errors:
        raise SystemExit("Question bank validation failed:\n- " + "\n- ".join(errors))

    print(f"[OK] question bank valid: {stats['questions']} questions")
    print(f"[OK] anchor questions: {stats['anchors']}")


if __name__ == "__main__":
    main()
