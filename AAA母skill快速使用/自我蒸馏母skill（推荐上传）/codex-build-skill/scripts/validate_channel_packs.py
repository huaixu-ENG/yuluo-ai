#!/usr/bin/env python3
"""Validate generated multi-channel packs."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

from common import load_json


ABSOLUTE_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/]{1}"),
    re.compile(r"/(?:Users|home|opt|etc|var|mnt|Volumes)/"),
)


def relative_path(base: Path, target: Path) -> str:
    rel = os.path.relpath(target, start=base).replace("\\", "/")
    if rel == ".":
        return "./"
    if not rel.startswith("."):
        return f"./{rel}"
    return rel


def check(base: Path, path: Path, label: str) -> dict[str, Any]:
    return {"label": label, "path": relative_path(base, path), "exists": path.exists()}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"[FAIL] {message}")


def contains_absolute_path(text: str) -> bool:
    return any(pattern.search(text) for pattern in ABSOLUTE_PATTERNS)


def validate_capability_matrix(packs_dir: Path) -> None:
    json_path = packs_dir / "channel-capability-matrix.json"
    md_path = packs_dir / "channel-capability-matrix.zh-CN.md"
    require(json_path.exists(), "missing channel-capability-matrix.json")
    require(md_path.exists(), "missing channel-capability-matrix.zh-CN.md")

    payload = load_json(json_path)
    channels = payload.get("channels", {})
    require({"codex", "gpt_builder", "chat"}.issubset(channels.keys()), "capability matrix missing channels")
    require("唯一承诺可端到端跑通本地流程" in channels["codex"]["promise_zh"], "codex promise mismatch")
    require("镜像 GPT 体验" in channels["gpt_builder"]["promise_zh"], "gpt builder promise mismatch")
    require("压缩版镜像体验" in channels["chat"]["promise_zh"], "chat promise mismatch")


def validate_required_files(packs_dir: Path, min_knowledge_files: int) -> list[dict[str, Any]]:
    checks = [
        check(packs_dir, packs_dir / "codex-pack" / "codex-runtime.zh-CN.md", "codex runtime"),
        check(packs_dir, packs_dir / "codex-pack" / "codex-runbook.zh-CN.md", "codex runbook"),
        check(packs_dir, packs_dir / "codex-pack" / "codex-capability-note.zh-CN.md", "codex capability note"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "instructions.zh-CN.md", "gpt instructions"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "conversation-starters.zh-CN.md", "gpt conversation starters"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "validation-prompts.zh-CN.md", "gpt validation prompts"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "validation-checklist.zh-CN.md", "gpt validation checklist"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "failure-log-template.zh-CN.md", "gpt failure log template"),
        check(packs_dir, packs_dir / "gpt-builder-pack" / "gpt-builder-handoff.json", "gpt handoff json"),
        check(packs_dir, packs_dir / "chat-pack" / "one-page-prompt.zh-CN.md", "chat one-page prompt"),
        check(packs_dir, packs_dir / "chat-pack" / "quick-intake-template.zh-CN.md", "chat quick intake template"),
        check(packs_dir, packs_dir / "chat-pack" / "manual-export-handoff-template.zh-CN.md", "chat manual export handoff"),
        check(packs_dir, packs_dir / "chat-pack" / "expectation-note.zh-CN.md", "chat expectation note"),
        check(packs_dir, packs_dir / "chat-pack" / "validation-prompts.zh-CN.md", "chat validation prompts"),
        check(packs_dir, packs_dir / "channel-packs.json", "channel summary json"),
        check(packs_dir, packs_dir / "source-child-skill" / "references" / "source-ledger.json", "portable source ledger"),
    ]
    missing = [item["label"] for item in checks if not item["exists"]]
    require(not missing, f"missing required files: {', '.join(missing)}")

    knowledge_dir = packs_dir / "gpt-builder-pack" / "knowledge"
    require(knowledge_dir.exists(), "missing gpt knowledge directory")
    files = [item for item in knowledge_dir.iterdir() if item.is_file()]
    require(len(files) >= min_knowledge_files, f"knowledge files fewer than {min_knowledge_files}")
    return checks


def validate_portability(packs_dir: Path) -> list[Path]:
    offenders: list[Path] = []
    for path in packs_dir.rglob("*"):
        if path.suffix.lower() not in {".md", ".json"} or not path.is_file():
            continue
        if path.name == "channel-pack-validation.json":
            continue
        text = path.read_text(encoding="utf-8")
        if contains_absolute_path(text):
            offenders.append(path)
    require(not offenders, "absolute paths still present in channel packs:\n" + "\n".join(str(path) for path in offenders))
    return offenders


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packs-dir", required=True)
    parser.add_argument("--min-knowledge-files", type=int, default=5)
    args = parser.parse_args()

    packs_dir = Path(args.packs_dir)
    validate_capability_matrix(packs_dir)
    checks = validate_required_files(packs_dir, args.min_knowledge_files)
    validate_portability(packs_dir)

    summary = {
        "packs_dir": "./",
        "checks": checks,
        "min_knowledge_files": args.min_knowledge_files,
        "portable": True,
    }
    (packs_dir / "channel-pack-validation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] validated channel packs under {packs_dir}")


if __name__ == "__main__":
    main()
