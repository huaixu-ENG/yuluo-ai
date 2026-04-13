#!/usr/bin/env python3
"""Run a reproducible end-to-end demo of export and refresh.

This is for maintainers to verify that the skill still works after edits.
The workflow intentionally exercises the real forge/refresh entrypoints instead of duplicating
their packaging logic inside this demo script.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--display-name", default="数字分身")
    args = parser.parse_args()

    root = Path(args.skill_root)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scripts = root / "scripts"
    samples = root / "assets" / "samples"

    persona = out / "persona-model.json"
    question_bank_lint = out / "question-bank-content-lint.json"
    stage_feedback_dir = out / "stage-feedback"
    export_work = out / "export"
    refresh_work = out / "refresh"
    build_cache = out / "_build"
    channel_packs = build_cache / "channel-packs"
    release_downloads = out / "release-downloads"
    public_release = out / "public-release" / "self-distillation-user-package"
    acceptance_workspaces = out / "qa-acceptance-workspaces"
    patch = refresh_work / "refresh-patch.json"
    stage_feedback_dir.mkdir(parents=True, exist_ok=True)
    export_work.mkdir(parents=True, exist_ok=True)
    refresh_work.mkdir(parents=True, exist_ok=True)

    run([sys.executable, str(scripts / "validate_question_bank.py"), "--question-bank", str(root / "assets/question_bank.json")])
    run([
        sys.executable,
        str(scripts / "lint_question_bank_content.py"),
        "--question-bank",
        str(root / "assets/question_bank.json"),
        "--threshold",
        "12",
        "--fail-on-threshold",
        "--out-json",
        str(question_bank_lint),
    ])
    run([
        sys.executable, str(scripts / "validate_distillation_inputs.py"),
        "--question-bank", str(root / "assets/question_bank.json"),
        "--answers", str(samples / "sample_answers.low.json"),
        "--evidence", str(samples / "sample_evidence.json"),
        "--new-material-json", str(samples / "sample_new_material.json"),
        "--answered-calibration-json", str(samples / "sample_answered_calibration.json"),
    ])
    run([
        sys.executable, str(scripts / "generate_stage_feedback.py"),
        "--question-bank", str(root / "assets/question_bank.json"),
        "--answers", str(samples / "sample_answers.low.json"),
        "--evidence", str(samples / "sample_evidence.json"),
        "--tier", "low",
        "--through-batch", "1",
        "--out", str(stage_feedback_dir / "batch-1.zh-CN.md"),
    ])
    run([
        sys.executable, str(scripts / "generate_stage_feedback.py"),
        "--question-bank", str(root / "assets/question_bank.json"),
        "--answers", str(samples / "sample_answers.low.json"),
        "--evidence", str(samples / "sample_evidence.json"),
        "--tier", "low",
        "--through-batch", "2",
        "--out", str(stage_feedback_dir / "batch-2.zh-CN.md"),
    ])
    run([
        sys.executable, str(scripts / "build_persona_model.py"),
        "--question-bank", str(root / "assets/question_bank.json"),
        "--answers", str(samples / "sample_answers.low.json"),
        "--evidence", str(samples / "sample_evidence.json"),
        "--tier", "low",
        "--out", str(persona),
    ])
    run([
        sys.executable, str(scripts / "forge_avatar_bundle.py"),
        "--workdir", str(export_work),
        "--skill-root", str(root),
        "--persona", str(persona),
        "--question-bank", str(root / "assets/question_bank.json"),
        "--display-name", args.display_name,
    ])
    run([
        sys.executable, str(scripts / "build_refresh_patch.py"),
        "--child-skill", str(export_work / "child-skill"),
        "--new-material-json", str(samples / "sample_new_material.json"),
        "--answered-calibration-json", str(samples / "sample_answered_calibration.json"),
        "--out", str(patch),
    ])
    run([
        sys.executable, str(scripts / "refresh_avatar_bundle.py"),
        "--skill-root", str(root),
        "--existing-child-skill", str(export_work / "child-skill"),
        "--patch-json", str(patch),
        "--out-workdir", str(refresh_work),
        "--display-name", args.display_name,
    ])
    run([
        sys.executable,
        str(scripts / "validate_avatar_outputs.py"),
        "--child-skill", str(refresh_work / "refreshed-child-skill"),
        "--launch-cn", str(refresh_work / "launch-sheet.zh-CN.md"),
        "--launch-en", str(refresh_work / "launch-sheet.en.md"),
        "--refresh-manifest", str(refresh_work / "refresh-manifest.json"),
    ])
    run([
        sys.executable,
        str(scripts / "build_channel_packs.py"),
        "--child-skill", str(refresh_work / "refreshed-child-skill"),
        "--out-dir", str(channel_packs),
    ])
    run([
        sys.executable,
        str(scripts / "validate_channel_packs.py"),
        "--packs-dir", str(channel_packs),
    ])
    run([
        sys.executable,
        str(scripts / "build_release_downloads.py"),
        "--skill-root", str(root),
        "--example-child-skill", str(refresh_work / "refreshed-child-skill"),
        "--out-dir", str(release_downloads),
    ])
    run([
        sys.executable,
        str(scripts / "validate_release_downloads.py"),
        "--release-dir", str(release_downloads),
    ])
    run([
        sys.executable,
        str(scripts / "build_user_release_package.py"),
        "--release-dir", str(release_downloads),
        "--out-dir", str(public_release),
        "--entry-root", str(root / "out"),
    ])
    run([
        sys.executable,
        str(scripts / "build_acceptance_workspaces.py"),
        "--release-dir", str(release_downloads),
        "--out-dir", str(acceptance_workspaces),
        "--repo-root", str(root),
    ])
    run([
        sys.executable,
        str(scripts / "validate_acceptance_workspaces.py"),
        "--workspaces-dir", str(acceptance_workspaces),
    ])
    print(f"[OK] demo pipeline finished under {out}")


if __name__ == "__main__":
    main()
