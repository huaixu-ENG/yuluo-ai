#!/usr/bin/env python3
"""Check whether a Codex acceptance workspace is self-contained and runnable."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


MIN_PYTHON = (3, 10)


def print_ok(message: str) -> None:
    print(f"[OK] {message}")


def print_fail(message: str) -> None:
    print(f"[FAIL] {message}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    required = [
        "codex-pack/codex-runtime.zh-CN.md",
        "codex-pack/codex-runbook.zh-CN.md",
        "codex-pack/codex-capability-note.zh-CN.md",
        "source-child-skill/SKILL.md",
        "scripts/run_demo_pipeline.py",
        "scripts/build_channel_packs.py",
        "scripts/validate_channel_packs.py",
        "scripts/check_codex_workspace.py",
        "assets/question_bank.json",
        "assets/samples/sample_answers.low.json",
        "references/avatar-export-design.zh-CN.md",
        "START-HERE.zh-CN.md",
        "SCORING-RUBRIC.zh-CN.md",
        "ACCEPTANCE-LOG.zh-CN.md",
        "results",
        "out",
    ]

    if sys.version_info[:2] < MIN_PYTHON:
        print_fail(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ is required")
        return 1
    print_ok(f"Python version: {sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}")

    missing = [item for item in required if not (root / item).exists()]
    if missing:
        for item in missing:
            print_fail(f"missing required path: {item}")
        return 1

    print_ok(f"Codex workspace root: {root}")
    print_ok(f"Required paths present: {len(required)} checked")
    print_ok("Workspace check passed")
    print_ok("Next step: python scripts/run_demo_pipeline.py --skill-root . --out-dir ./out/demo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
