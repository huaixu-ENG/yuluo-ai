#!/usr/bin/env python3
"""Check whether the local environment can run the self-distillation demo flow."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any

MIN_PYTHON = (3, 10)

REQUIRED_FILES = [
    "SKILL.md",
    "README.md",
    "README.en.md",
    "README.zh-CN.md",
    "assets/question_bank.json",
    "assets/samples/sample_answers.low.json",
    "assets/samples/sample_evidence.json",
    "assets/samples/sample_new_material.json",
    "assets/samples/sample_answered_calibration.json",
    "scripts/run_demo_pipeline.py",
    "scripts/build_persona_model.py",
    "scripts/forge_avatar_bundle.py",
    "scripts/refresh_avatar_bundle.py",
    "scripts/validate_question_bank.py",
    "scripts/validate_distillation_inputs.py",
]

JSON_FILES = [
    "assets/question_bank.json",
    "assets/samples/sample_answers.low.json",
    "assets/samples/sample_evidence.json",
    "assets/samples/sample_new_material.json",
    "assets/samples/sample_answered_calibration.json",
    "assets/samples/sample_refresh_patch.json",
]


def print_ok(message: str) -> None:
    print(f"[OK] {message}")


def print_warn(message: str) -> None:
    print(f"[WARN] {message}")


def print_fail(message: str) -> None:
    print(f"[FAIL] {message}")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def check_python() -> list[str]:
    failures: list[str] = []
    current = sys.version_info[:3]
    if current < MIN_PYTHON:
        failures.append(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required, found "
            f"{current[0]}.{current[1]}.{current[2]}"
        )
    else:
        print_ok(f"Python version: {current[0]}.{current[1]}.{current[2]}")
    return failures


def check_required_files(root: Path) -> list[str]:
    failures: list[str] = []
    for rel in REQUIRED_FILES:
        path = root / rel
        if not path.exists():
            failures.append(f"Missing required file: {rel}")
    if not failures:
        print_ok(f"Required files present: {len(REQUIRED_FILES)} checked")
    return failures


def check_json_inputs(root: Path) -> list[str]:
    failures: list[str] = []
    for rel in JSON_FILES:
        path = root / rel
        try:
            payload = load_json(path)
        except Exception as exc:
            failures.append(f"Invalid JSON in {rel}: {exc}")
            continue

        if rel.endswith("question_bank.json"):
            if not isinstance(payload, list) or not payload:
                failures.append("assets/question_bank.json must be a non-empty array")
            else:
                print_ok(f"Question bank parsed: {len(payload)} questions")
        elif rel.endswith("sample_answers.low.json"):
            if not isinstance(payload, list) or not payload:
                failures.append("sample_answers.low.json must be a non-empty array")
            else:
                print_ok(f"Low-tier sample answers parsed: {len(payload)} answers")
        elif rel.endswith("sample_evidence.json"):
            items = payload.get("items") if isinstance(payload, dict) else None
            if not isinstance(items, list) or not items:
                failures.append("sample_evidence.json must contain a non-empty items list")
            else:
                print_ok(f"Sample evidence parsed: {len(items)} items")
        else:
            print_ok(f"Parsed JSON: {rel}")
    return failures


def check_platform_notes() -> list[str]:
    warnings: list[str] = []
    system = platform.system()
    print_ok(f"Platform: {system}")
    print_ok("Core Python scripts currently use only the standard library")
    if system != "Windows":
        warnings.append(
            "PDF summary scripts are PowerShell-oriented; core distillation scripts remain portable."
        )
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[1]),
        help="Repository root. Defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as failures.",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    print_ok(f"Repository root: {root}")

    if not (root / "SKILL.md").exists():
        print_fail(f"{root} does not look like the repository root")
        return 1

    failures: list[str] = []
    warnings: list[str] = []

    failures.extend(check_python())
    failures.extend(check_required_files(root))
    failures.extend(check_json_inputs(root))
    warnings.extend(check_platform_notes())

    for warning in warnings:
        print_warn(warning)

    if failures:
        for failure in failures:
            print_fail(failure)
        return 1

    if warnings and args.strict:
        for warning in warnings:
            print_fail(f"Strict mode treats warning as failure: {warning}")
        return 1

    print_ok("Environment check passed")
    print_ok("Next step: python scripts/run_demo_pipeline.py --skill-root . --out-dir ./out/demo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
