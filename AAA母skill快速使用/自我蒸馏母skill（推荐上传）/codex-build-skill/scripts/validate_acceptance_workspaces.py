#!/usr/bin/env python3
"""Validate QA acceptance workspaces built from release downloads."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any

from build_release_downloads import sha256_directory, sha256_file
from common import load_json


ABSOLUTE_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/]{1}"),
    re.compile(r"/(?:Users|home|opt|etc|var|mnt|Volumes)/"),
)
QA_NAME_PATTERNS = (
    "ACCEPTANCE-LOG",
    "SCORING-RUBRIC",
    "START-HERE",
    "codex-runbook",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"[FAIL] {message}")


def contains_absolute_path(text: str) -> bool:
    return any(pattern.search(text) for pattern in ABSOLUTE_PATTERNS)


def relative_path(base: Path, target: Path) -> str:
    rel = os.path.relpath(target, start=base).replace("\\", "/")
    if rel == ".":
        return "./"
    if not rel.startswith("."):
        return f"./{rel}"
    return rel


def check(base: Path, path: Path, label: str) -> dict[str, Any]:
    return {"label": label, "path": relative_path(base, path), "exists": path.exists()}


def scan_for_absolute_paths(root: Path) -> list[str]:
    offenders: list[str] = []
    for path in root.rglob("*"):
        if path.name == "acceptance-workspace-validation.json" or not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        if contains_absolute_path(text):
            offenders.append(relative_path(root, path))
    return offenders


def scan_package_for_qa_files(root: Path) -> list[str]:
    offenders: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(token in path.name for token in QA_NAME_PATTERNS):
            offenders.append(relative_path(root, path))
    return offenders


def expected_workspaces(packages: dict[str, Any]) -> list[tuple[str, str, str]]:
    specs = [("codex-build-acceptance-workspace", "codex_build", "codex-build-skill")]
    if "codex_live_example" in packages:
        specs.append(("codex-live-acceptance-workspace", "codex_live_example", "codex-live-skill"))
    if "gpt_builder" in packages:
        specs.append(("gpt-builder-acceptance-workspace", "gpt_builder", "gpt-builder-package"))
    if "chat" in packages:
        specs.append(("chat-acceptance-workspace", "chat", "chat-lite-package"))
    return specs


def expected_single_files(manifest_key: str) -> list[str]:
    if manifest_key == "codex_build":
        return [
            "self-distillation-codex-build.skill",
            "self-distillation-codex-build-dialog.zh-CN.md",
        ]
    if manifest_key == "codex_live_example":
        return [
            "self-distillation-codex-live-example.skill",
            "self-distillation-codex-live-example-dialog.zh-CN.md",
        ]
    return []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspaces-dir", required=True)
    args = parser.parse_args()

    root = Path(args.workspaces_dir)
    required_roots = [
        root / "START-HERE.zh-CN.md",
        root / "README-START.zh-CN.md",
        root / "ACCEPTANCE-SUMMARY.zh-CN.md",
        root / "release-manifest.json",
    ]
    require(all(path.exists() for path in required_roots), "top-level QA acceptance files missing")

    manifest = load_json(root / "release-manifest.json")
    packages = manifest.get("packages", {})
    expected = expected_workspaces(packages)

    checks: list[dict[str, Any]] = []
    for workspace_name, _, package_name in expected:
        workspace = root / workspace_name
        package = workspace / "package-under-test" / package_name
        checks.extend(
            [
                check(root, workspace / "START-HERE.zh-CN.md", f"{workspace_name} start-here"),
                check(root, workspace / "README-START.zh-CN.md", f"{workspace_name} readme-start"),
                check(root, workspace / "ACCEPTANCE-LOG.zh-CN.md", f"{workspace_name} acceptance-log"),
                check(root, workspace / "SCORING-RUBRIC.zh-CN.md", f"{workspace_name} scoring-rubric"),
                check(root, workspace / "results", f"{workspace_name} results dir"),
                check(root, workspace / "package-under-test", f"{workspace_name} package root"),
                check(root, package, f"{workspace_name} package under test"),
            ]
        )
        for filename in expected_single_files(_):
            checks.extend(
                [
                    check(root, workspace / "single-file", f"{workspace_name} single-file dir"),
                    check(root, workspace / "single-file" / filename, f"{workspace_name} {filename}"),
                ]
            )
    missing = [item["label"] for item in checks if not item["exists"]]
    require(not missing, f"missing required QA workspace files: {', '.join(missing)}")

    qa_doc_offenders = scan_for_absolute_paths(root)
    require(not qa_doc_offenders, "absolute paths still present in QA workspaces:\n" + "\n".join(qa_doc_offenders))

    hash_failures: list[str] = []
    qa_file_leaks: list[str] = []
    for workspace_name, manifest_key, package_name in expected:
        package = root / workspace_name / "package-under-test" / package_name
        entry = packages.get(manifest_key)
        require(isinstance(entry, dict), f"release manifest missing package entry for {manifest_key}")
        if sha256_directory(package) != entry.get("directory_sha256"):
            hash_failures.append(f"{workspace_name}: package-under-test hash does not match release manifest")
        qa_file_leaks.extend(f"{workspace_name}: {item}" for item in scan_package_for_qa_files(package))
        artifacts = entry.get("artifacts", {})
        for filename, artifact_key in (
            ("self-distillation-codex-build.skill", "skill_archive"),
            ("self-distillation-codex-build-dialog.zh-CN.md", "dialog_markdown"),
            ("self-distillation-codex-live-example.skill", "skill_archive"),
            ("self-distillation-codex-live-example-dialog.zh-CN.md", "dialog_markdown"),
        ):
            if filename not in expected_single_files(manifest_key):
                continue
            copied = root / workspace_name / "single-file" / filename
            artifact = artifacts.get(artifact_key, {})
            if sha256_file(copied) != artifact.get("sha256"):
                hash_failures.append(f"{workspace_name}: {filename} hash does not match release manifest")

    require(not hash_failures, "\n".join(hash_failures))
    require(not qa_file_leaks, "QA-only files leaked into package-under-test:\n" + "\n".join(qa_file_leaks))

    summary = {
        "workspaces_dir": "./",
        "checks": checks,
        "release_manifest": "./release-manifest.json",
        "package_under_test_matches_release": True,
        "single_file_matches_release": True,
        "qa_wrapper_separated": True,
        "mother_first_qa": True,
    }
    (root / "acceptance-workspace-validation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] validated QA acceptance workspaces under {root}")


if __name__ == "__main__":
    main()
