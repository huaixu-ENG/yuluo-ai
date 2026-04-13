#!/usr/bin/env python3
"""Lint high-frequency prompt stems in question_bank.json."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from common import load_json


def prompt_prefix(prompt: str) -> str:
    cleaned = " ".join(prompt.split())
    for separator in ("，", ",", "：", ":"):
        if separator in cleaned:
            return cleaned.split(separator, 1)[0]
    return cleaned[:14]


def lint_question_bank(questions: list[dict[str, Any]], threshold: int) -> dict[str, Any]:
    counter: Counter[str] = Counter()
    for question in questions:
        prompt = str(question.get("prompt_cn") or question.get("prompt") or question.get("stem") or "").strip()
        if prompt:
            counter[prompt_prefix(prompt)] += 1

    offenders = [
        {"prefix": prefix, "count": count}
        for prefix, count in counter.most_common()
        if count > threshold
    ]
    return {
        "threshold": threshold,
        "question_count": len(questions),
        "top_prefixes": [{"prefix": prefix, "count": count} for prefix, count in counter.most_common(12)],
        "offenders": offenders,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question-bank", required=True)
    parser.add_argument("--threshold", type=int, default=12)
    parser.add_argument("--out-json")
    parser.add_argument("--fail-on-threshold", action="store_true")
    args = parser.parse_args()

    questions = load_json(args.question_bank)
    report = lint_question_bank(questions, args.threshold)

    if args.out_json:
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if report["offenders"]:
        lines = [f"- {item['prefix']} ({item['count']})" for item in report["offenders"]]
        message = "Question bank content lint found high-frequency prompt stems:\n" + "\n".join(lines)
        if args.fail_on_threshold:
            raise SystemExit(message)
        print(f"[WARN] {message}")
    else:
        print(f"[OK] question bank content lint passed (threshold={args.threshold})")


if __name__ == "__main__":
    main()
