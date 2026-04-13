#!/usr/bin/env python3
"""Validate public release downloads."""

from __future__ import annotations

import argparse
import json
import os
import py_compile
import re
import tempfile
import zipfile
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


def relative_path(base: Path, target: Path) -> str:
    rel = os.path.relpath(target, start=base).replace("\\", "/")
    if rel == ".":
        return "./"
    if not rel.startswith("."):
        return f"./{rel}"
    return rel


def check(base: Path, path: Path, label: str) -> dict[str, Any]:
    return {"label": label, "path": relative_path(base, path), "exists": path.exists()}


def contains_absolute_path(text: str) -> bool:
    return any(pattern.search(text) for pattern in ABSOLUTE_PATTERNS)


def contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def validate_required_files(release_dir: Path, has_live_example: bool) -> list[dict[str, Any]]:
    checks = [
        check(release_dir, release_dir / "DOWNLOAD-START.zh-CN.md", "download start"),
        check(release_dir, release_dir / "release-manifest.json", "release manifest"),
        check(release_dir, release_dir / "codex-build-skill" / "SKILL.md", "codex build skill"),
        check(release_dir, release_dir / "codex-build-skill" / "README-START.zh-CN.md", "codex build readme"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "tier-design.zh-CN.md", "codex tier design"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "quick-mirror-preview.zh-CN.md", "codex quick mirror preview"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "why-this-is-not-a-diagnosis.zh-CN.md", "codex why-not-diagnosis"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "examples" / "example-quick-mirror-output.zh-CN.md", "codex example quick mirror"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "examples" / "example-stage-feedback.zh-CN.md", "codex example stage feedback"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "examples" / "example-final-mirror-report.zh-CN.md", "codex example final mirror"),
        check(release_dir, release_dir / "codex-build-skill" / "references" / "examples" / "example-child-skill-overview.zh-CN.md", "codex example child overview"),
        check(release_dir, release_dir / "codex-build-skill" / "assets" / "question_bank.json", "codex question bank"),
        check(release_dir, release_dir / "codex-build-skill" / "assets" / "quick_mirror_preview.json", "codex quick preview asset"),
        check(release_dir, release_dir / "codex-build-skill" / "assets" / "samples", "codex samples dir"),
        check(release_dir, release_dir / "codex-build-skill" / "scripts", "codex scripts dir"),
        check(release_dir, release_dir / "codex-build-skill" / "requirements.txt", "codex requirements"),
        check(release_dir, release_dir / "self-distillation-codex-build.zip", "codex build zip"),
        check(release_dir, release_dir / "self-distillation-codex-build.skill", "codex build skill archive"),
        check(release_dir, release_dir / "self-distillation-codex-build-dialog.zh-CN.md", "codex build dialog markdown"),
    ]

    if has_live_example:
        checks.extend(
            [
                check(release_dir, release_dir / "examples" / "codex-live-skill" / "SKILL.md", "codex live example skill"),
                check(release_dir, release_dir / "examples" / "codex-live-skill" / "README-START.zh-CN.md", "codex live example readme"),
                check(release_dir, release_dir / "examples" / "codex-live-skill" / "references" / "method-transparency.zh-CN.md", "codex live method transparency"),
                check(release_dir, release_dir / "gpt-builder-package" / "README-START.zh-CN.md", "gpt package readme"),
                check(release_dir, release_dir / "gpt-builder-package" / "instructions.zh-CN.md", "gpt instructions"),
                check(release_dir, release_dir / "gpt-builder-package" / "knowledge", "gpt knowledge dir"),
                check(release_dir, release_dir / "gpt-builder-package" / "conversation-starters.zh-CN.md", "gpt starters"),
                check(release_dir, release_dir / "gpt-builder-package" / "validation-prompts.zh-CN.md", "gpt validation prompts"),
                check(release_dir, release_dir / "chat-lite-package" / "README-START.zh-CN.md", "chat package readme"),
                check(release_dir, release_dir / "chat-lite-package" / "one-page-prompt.zh-CN.md", "chat prompt"),
                check(release_dir, release_dir / "chat-lite-package" / "quick-intake-template.zh-CN.md", "chat intake"),
                check(release_dir, release_dir / "chat-lite-package" / "expectation-note.zh-CN.md", "chat expectation"),
                check(release_dir, release_dir / "chat-lite-package" / "validation-prompts.zh-CN.md", "chat validation prompts"),
                check(release_dir, release_dir / "self-distillation-codex-live-example.zip", "codex live example zip"),
                check(release_dir, release_dir / "self-distillation-codex-live-example.skill", "codex live example skill archive"),
                check(release_dir, release_dir / "self-distillation-codex-live-example-dialog.zh-CN.md", "codex live example dialog markdown"),
                check(release_dir, release_dir / "self-distillation-gpt-builder.zip", "gpt zip"),
                check(release_dir, release_dir / "self-distillation-chat-lite.zip", "chat zip"),
            ]
        )

    checks.append(check(release_dir, release_dir / "self-distillation-release-bundle.zip", "bundle zip"))
    missing = [item["label"] for item in checks if not item["exists"]]
    require(not missing, f"missing required release files: {', '.join(missing)}")
    return checks


def validate_no_qa_filenames(release_dir: Path) -> list[str]:
    offenders: list[str] = []
    for path in release_dir.rglob("*"):
        if not path.is_file():
            continue
        if any(token in path.name for token in QA_NAME_PATTERNS):
            offenders.append(relative_path(release_dir, path))
    require(not offenders, "QA-only files leaked into release downloads:\n" + "\n".join(offenders))
    return offenders


def validate_portability(release_dir: Path) -> list[str]:
    offenders: list[str] = []
    for path in release_dir.rglob("*"):
        if path.name == "release-validation.json" or not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        if contains_absolute_path(text):
            offenders.append(relative_path(release_dir, path))
    require(not offenders, "absolute paths still present in release downloads:\n" + "\n".join(offenders))
    return offenders


def validate_manifest(release_dir: Path) -> tuple[dict[str, Any], bool]:
    manifest = load_json(release_dir / "release-manifest.json")
    packages = manifest.get("packages", {})
    require("codex_build" in packages, "release manifest missing codex_build entry")
    has_live_example = "codex_live_example" in packages

    required_roles = {
        "codex_build": ("primary_entry", "first_time_build"),
        "gpt_builder": ("primary_entry", "platform_mapping"),
        "chat": ("primary_entry", "chat_lite"),
    }
    optional_roles = {
        "codex_live_example": ("secondary_example", "post_distillation_runtime"),
    }

    for key, entry in packages.items():
        package_dir = (release_dir / entry["directory"]).resolve()
        package_zip = (release_dir / entry["zip"]).resolve()
        require(package_dir.exists(), f"release manifest directory missing for {key}")
        require(package_zip.exists(), f"release manifest zip missing for {key}")
        require(sha256_directory(package_dir) == entry["directory_sha256"], f"directory hash mismatch for {key}")
        require(sha256_file(package_zip) == entry["zip_sha256"], f"zip hash mismatch for {key}")
        artifacts = entry.get("artifacts", {})
        require(isinstance(artifacts, dict), f"release manifest missing artifacts map for {key}")
        require(
            artifacts.get("directory", {}).get("path") == entry["directory"]
            and artifacts.get("directory", {}).get("sha256") == entry["directory_sha256"],
            f"directory artifact mismatch for {key}",
        )
        require(
            artifacts.get("zip", {}).get("path") == entry["zip"]
            and artifacts.get("zip", {}).get("sha256") == entry["zip_sha256"],
            f"zip artifact mismatch for {key}",
        )
        if key in {"codex_build", "codex_live_example"}:
            skill_archive = artifacts.get("skill_archive", {})
            dialog_markdown = artifacts.get("dialog_markdown", {})
            require(skill_archive.get("format") == "skill_archive", f"{key} missing skill_archive artifact")
            require(dialog_markdown.get("format") == "dialog_markdown", f"{key} missing dialog_markdown artifact")
            skill_archive_path = (release_dir / skill_archive.get("path", "")).resolve()
            dialog_markdown_path = (release_dir / dialog_markdown.get("path", "")).resolve()
            require(skill_archive_path.exists(), f"skill archive missing for {key}")
            require(dialog_markdown_path.exists(), f"dialog markdown missing for {key}")
            require(sha256_file(skill_archive_path) == skill_archive.get("sha256"), f"skill archive hash mismatch for {key}")
            require(sha256_file(dialog_markdown_path) == dialog_markdown.get("sha256"), f"dialog markdown hash mismatch for {key}")

    for key, (role, entry_mode) in required_roles.items():
        if key not in packages:
            if key in {"gpt_builder", "chat"} and not has_live_example:
                continue
            raise SystemExit(f"[FAIL] release manifest missing package entry for {key}")
        require(packages[key].get("role") == role, f"{key} role should be {role}")
        require(packages[key].get("entry_mode") == entry_mode, f"{key} entry_mode should be {entry_mode}")

    for key, (role, entry_mode) in optional_roles.items():
        if key not in packages:
            continue
        require(packages[key].get("role") == role, f"{key} role should be {role}")
        require(packages[key].get("entry_mode") == entry_mode, f"{key} entry_mode should be {entry_mode}")

    bundle = manifest.get("bundle", {})
    bundle_zip = (release_dir / bundle.get("zip", "")).resolve()
    require(bundle_zip.exists(), "bundle zip missing from release manifest")
    require(sha256_file(bundle_zip) == bundle.get("zip_sha256"), "bundle zip hash mismatch")
    return manifest, has_live_example


def validate_skill_archive(archive_path: Path, expected_root: str, required_member: str) -> None:
    require(zipfile.is_zipfile(archive_path), f"{archive_path.name} is not a valid zip-style .skill archive")
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
    require(names, f"{archive_path.name} is empty")
    offenders = [name for name in names if not name.startswith(f"{expected_root}/")]
    require(not offenders, f"{archive_path.name} contains entries outside {expected_root}/")
    require(required_member in names, f"{archive_path.name} missing {required_member}")


def validate_dialog_markdown(release_dir: Path, has_live_example: bool) -> None:
    question_bank = load_json(release_dir / "codex-build-skill" / "assets" / "question_bank.json")
    preview_spec = load_json(release_dir / "codex-build-skill" / "assets" / "quick_mirror_preview.json")
    build_dialog = (release_dir / "self-distillation-codex-build-dialog.zh-CN.md").read_text(encoding="utf-8")
    require("Quick Mirror / 15 分钟预览" in build_dialog, "codex build dialog markdown missing quick preview entry")
    require("对话能力与本地能力" in build_dialog, "codex build dialog markdown missing capability split")
    require("Tier selection / 档位选择" in build_dialog, "codex build dialog markdown missing tier selection")
    require("见己 36 / low" in build_dialog, "codex build dialog markdown missing low tier")
    require("百镜 108 / mid" in build_dialog, "codex build dialog markdown missing mid tier")
    require("九渊 333 / high" in build_dialog, "codex build dialog markdown missing high tier")
    require("<question_bank_appendix>" in build_dialog, "codex build dialog markdown missing question appendix")
    require("<quick_preview_appendix>" in build_dialog, "codex build dialog markdown missing quick preview appendix")
    require("固定锚点批次附录" in build_dialog, "codex build dialog markdown missing fixed anchor appendix wording")
    require("自适应候选题池附录" in build_dialog, "codex build dialog markdown missing adaptive candidate appendix wording")
    require("先补资料再压实" in build_dialog, "codex build dialog markdown missing post-tier material-first recommendation")
    require("固定前段问题 → 自适应后段问题 → 集中资料吸收" in build_dialog, "codex build dialog markdown missing hybrid material flow wording")
    preview_missing = [question_id for question_id in preview_spec.get("question_ids", []) if question_id not in build_dialog]
    require(not preview_missing, "codex build dialog markdown missing preview question ids:\n" + "\n".join(preview_missing))
    tradeoff_missing: list[str] = []
    for question in question_bank:
        if question.get("type") != "tradeoff_ab":
            continue
        options = question.get("options", {})
        if options.get("A", "") not in build_dialog or options.get("B", "") not in build_dialog:
            tradeoff_missing.append(question["id"])
    require(not tradeoff_missing, "codex build dialog markdown missing A/B options:\n" + "\n".join(tradeoff_missing[:20]))

    validate_skill_archive(
        release_dir / "self-distillation-codex-build.skill",
        "codex-build-skill",
        "codex-build-skill/SKILL.md",
    )

    if not has_live_example:
        return

    live_dialog = (release_dir / "self-distillation-codex-live-example-dialog.zh-CN.md").read_text(encoding="utf-8")
    require("## Tier selection / 档位选择" not in live_dialog, "codex live dialog markdown should not expose build-first tier section")
    require("见己 36 / low" not in live_dialog, "codex live dialog markdown should not embed low-tier build appendix")
    require("百镜 108 / mid" not in live_dialog, "codex live dialog markdown should not embed mid-tier build appendix")
    require("九渊 333 / high" not in live_dialog, "codex live dialog markdown should not embed high-tier build appendix")
    require("蒸馏完成后的运行包" in live_dialog, "codex live dialog markdown must state secondary runtime role")
    validate_skill_archive(
        release_dir / "self-distillation-codex-live-example.skill",
        "codex-live-skill",
        "codex-live-skill/SKILL.md",
    )


def validate_public_python_scripts(release_dir: Path, has_live_example: bool) -> None:
    script_roots = [release_dir / "codex-build-skill" / "scripts"]
    if has_live_example:
        script_roots.append(release_dir / "examples" / "codex-live-skill" / "scripts")

    with tempfile.TemporaryDirectory(prefix="release-compile-") as temp_dir:
        temp_root = Path(temp_dir)
        for script_root in script_roots:
            script_files = sorted(script_root.glob("*.py"))
            require(script_files, f"public script directory is empty: {relative_path(release_dir, script_root)}")
            for script_path in script_files:
                try:
                    py_compile.compile(
                        str(script_path),
                        cfile=str(temp_root / f"{script_root.parent.name}-{script_path.stem}.pyc"),
                        doraise=True,
                    )
                except py_compile.PyCompileError as exc:
                    raise SystemExit(f"[FAIL] release script failed to compile: {relative_path(release_dir, script_path)}\n{exc.msg}") from exc


def validate_english_docs(release_dir: Path) -> None:
    offenders: list[str] = []
    for path in release_dir.rglob("*.en.md"):
        if contains_cjk(path.read_text(encoding="utf-8")):
            offenders.append(relative_path(release_dir, path))
    require(not offenders, "public English docs still contain Chinese text:\n" + "\n".join(offenders))


def validate_codex_roles(release_dir: Path, has_live_example: bool) -> None:
    build_skill = release_dir / "codex-build-skill" / "SKILL.md"
    build_text = build_skill.read_text(encoding="utf-8")
    require("Quick Mirror / 15 分钟预览" in build_text, "codex-build-skill/SKILL.md missing quick preview entry")
    require("Capability tracks / 对话能力与本地能力" in build_text, "codex-build-skill/SKILL.md missing capability split")
    require("Tier selection / 档位选择" in build_text, "codex-build-skill/SKILL.md missing tier selection entry")
    require("forge-avatar" in build_text and "refresh-avatar" in build_text, "codex-build-skill/SKILL.md missing build/refresh flow")
    require("固定前段" in build_text and "自适应后段" in build_text, "codex-build-skill/SKILL.md missing fixed-front + adaptive-back flow")
    require("先补资料再压实" in build_text, "codex-build-skill/SKILL.md missing material-first next step")
    require("Do **not** automatically continue from `low` into **forge-avatar**." in build_text, "codex-build-skill/SKILL.md still allows auto forge after low")

    if not has_live_example:
        return

    live_skill = release_dir / "examples" / "codex-live-skill" / "SKILL.md"
    live_readme = release_dir / "examples" / "codex-live-skill" / "README-START.zh-CN.md"
    live_text = live_skill.read_text(encoding="utf-8")
    readme_text = live_readme.read_text(encoding="utf-8")
    require("Tier selection / 档位选择" not in live_text, "codex-live-skill example should not contain build-first tier selection")
    require("不是第一次使用时的默认入口" in readme_text, "codex-live-skill example readme must clearly mark secondary role")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--release-dir", required=True)
    args = parser.parse_args()

    release_dir = Path(args.release_dir)
    manifest, has_live_example = validate_manifest(release_dir)
    checks = validate_required_files(release_dir, has_live_example)
    validate_no_qa_filenames(release_dir)
    validate_portability(release_dir)
    validate_public_python_scripts(release_dir, has_live_example)
    validate_english_docs(release_dir)
    validate_codex_roles(release_dir, has_live_example)
    validate_dialog_markdown(release_dir, has_live_example)

    summary = {
        "release_dir": "./",
        "checks": checks,
        "portable_public_packages": True,
        "qa_separated": True,
        "mother_first_release": True,
        "has_live_example": has_live_example,
        "packages": manifest.get("packages", {}),
    }
    (release_dir / "release-validation.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] validated release downloads under {release_dir}")


if __name__ == "__main__":
    main()
