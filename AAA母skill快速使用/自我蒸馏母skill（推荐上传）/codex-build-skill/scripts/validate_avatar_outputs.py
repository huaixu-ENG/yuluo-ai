#!/usr/bin/env python3
"""Validate generated avatar export artifacts beyond mere file existence."""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import tempfile
from pathlib import Path


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def ensure(cond: bool, message: str) -> None:
    if not cond:
        raise SystemExit(message)


def contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def expect_path(payload: dict, key: str) -> Path:
    value = payload.get(key)
    ensure(isinstance(value, str) and value.strip(), f"manifest missing {key}")
    path = Path(value)
    ensure(path.exists(), f"manifest path does not exist for {key}: {path}")
    return path.resolve()


def validate_source_ledger(source: dict, launch_cn_path: Path, launch_en_path: Path) -> None:
    required_keys = [
        "generated_from",
        "memory_snapshot_source",
        "agent_kernel_source",
        "report_source",
        "micro_calibration_source",
        "launch_docs",
    ]
    for key in required_keys:
        ensure(key in source, f"source-ledger.json missing {key}")

    ensure(source.get("generated_from") == "self-distillation", "source-ledger.json generated_from mismatch")
    ensure(
        isinstance(source.get("memory_snapshot_source"), str) and source["memory_snapshot_source"].strip(),
        "source-ledger.json missing memory_snapshot_source",
    )
    ensure(
        isinstance(source.get("agent_kernel_source"), str) and source["agent_kernel_source"].strip(),
        "source-ledger.json missing agent_kernel_source",
    )
    ensure(
        isinstance(source.get("report_source"), str) and source["report_source"].strip(),
        "source-ledger.json missing report_source",
    )
    ensure(
        isinstance(source.get("micro_calibration_source"), str) and source["micro_calibration_source"].strip(),
        "source-ledger.json missing micro_calibration_source",
    )

    launch_docs = source.get("launch_docs")
    ensure(isinstance(launch_docs, list) and len(launch_docs) == 2, "source-ledger.json launch_docs must contain exactly 2 items")
    ensure(
        launch_docs == [launch_cn_path.name, launch_en_path.name],
        "source-ledger.json launch_docs do not match provided launch sheet names",
    )

    refresh_history = source.get("refresh_history", [])
    ensure(isinstance(refresh_history, list), "source-ledger.json refresh_history must be a list")
    for idx, item in enumerate(refresh_history):
        ensure(isinstance(item, dict), f"source-ledger.json refresh_history[{idx}] must be an object")
        ensure(
            isinstance(item.get("patch_file"), str) and item["patch_file"].strip(),
            f"source-ledger.json refresh_history[{idx}] missing patch_file",
        )
        ensure(
            isinstance(item.get("summary"), str) and item["summary"].strip(),
            f"source-ledger.json refresh_history[{idx}] missing summary",
        )
        ensure(
            isinstance(item.get("new_material", []), list),
            f"source-ledger.json refresh_history[{idx}] new_material must be a list",
        )
        ensure(
            isinstance(item.get("round"), int) and item["round"] >= 1,
            f"source-ledger.json refresh_history[{idx}] missing valid round",
        )
        ensure(
            isinstance(item.get("applied_at"), str) and item["applied_at"].strip(),
            f"source-ledger.json refresh_history[{idx}] missing applied_at",
        )
        ensure(
            isinstance(item.get("new_material_count"), int) and item["new_material_count"] >= 0,
            f"source-ledger.json refresh_history[{idx}] missing new_material_count",
        )
        ensure(
            isinstance(item.get("answered_calibration_count"), int) and item["answered_calibration_count"] >= 0,
            f"source-ledger.json refresh_history[{idx}] missing answered_calibration_count",
        )
        ensure(
            isinstance(item.get("refresh_changelog"), str) and item["refresh_changelog"].strip(),
            f"source-ledger.json refresh_history[{idx}] missing refresh_changelog",
        )
        ensure(
            Path(item["refresh_changelog"]).exists(),
            f"source-ledger.json refresh_history[{idx}] refresh_changelog path does not exist",
        )
        ensure(
            isinstance(item.get("refresh_dimensions_json"), str) and item["refresh_dimensions_json"].strip(),
            f"source-ledger.json refresh_history[{idx}] missing refresh_dimensions_json",
        )
        ensure(
            Path(item["refresh_dimensions_json"]).exists(),
            f"source-ledger.json refresh_history[{idx}] refresh_dimensions_json path does not exist",
        )
        if item.get("refresh_dimensions_md"):
            ensure(
                Path(item["refresh_dimensions_md"]).exists(),
                f"source-ledger.json refresh_history[{idx}] refresh_dimensions_md path does not exist",
            )
        changed_dimensions = item.get("changed_dimensions", [])
        ensure(
            isinstance(changed_dimensions, list) and all(isinstance(part, str) and part for part in changed_dimensions),
            f"source-ledger.json refresh_history[{idx}] changed_dimensions must be a string list",
        )
        trajectory_labels = item.get("trajectory_labels", [])
        ensure(
            isinstance(trajectory_labels, list) and all(isinstance(part, str) and part for part in trajectory_labels),
            f"source-ledger.json refresh_history[{idx}] trajectory_labels must be a string list",
        )


def validate_micro_questions(micro: dict) -> None:
    questions = micro.get("questions", [])
    ensure(3 <= len(questions) <= 7, "micro calibration question count must be between 3 and 7")
    for idx, question in enumerate(questions, start=1):
        ensure(isinstance(question, dict), f"micro question {idx} must be an object")
        qtype = question.get("type")
        ensure(isinstance(question.get("prompt_cn"), str) and question["prompt_cn"].strip(), f"micro question {idx} missing prompt_cn")
        if qtype == "tradeoff_ab":
            options = question.get("options")
            ensure(isinstance(options, dict), f"micro question {idx} tradeoff_ab missing options")
            ensure(isinstance(options.get("A"), str) and options["A"].strip(), f"micro question {idx} tradeoff_ab missing option A")
            ensure(isinstance(options.get("B"), str) and options["B"].strip(), f"micro question {idx} tradeoff_ab missing option B")
        if qtype == "scale_5":
            ensure(
                isinstance(question.get("response_hint_cn"), str) and question["response_hint_cn"].strip(),
                f"micro question {idx} scale_5 missing response_hint_cn",
            )


def validate_child_scripts_compile(child: Path) -> None:
    script_files = sorted((child / "scripts").glob("*.py"))
    ensure(script_files, "child skill scripts directory is empty")
    with tempfile.TemporaryDirectory(prefix="avatar-compile-") as temp_dir:
        temp_root = Path(temp_dir)
        for script_path in script_files:
            try:
                py_compile.compile(
                    str(script_path),
                    cfile=str(temp_root / f"{script_path.stem}.pyc"),
                    doraise=True,
                )
            except py_compile.PyCompileError as exc:
                raise SystemExit(f"child skill script failed to compile: {script_path}\n{exc.msg}") from exc


def validate_export_manifest(manifest_path: Path, child: Path, launch_cn_path: Path, launch_en_path: Path) -> None:
    manifest = load_json(manifest_path)
    required_keys = [
        "display_name",
        "persona",
        "report",
        "kernel",
        "memory",
        "micro",
        "launch_cn",
        "launch_en",
        "child_skill_dir",
        "child_skill_zip",
        "user_guide_zh",
        "user_guide_en",
        "install_readiness_json",
        "install_readiness_md",
        "delivery_handoff",
    ]
    for key in required_keys:
        ensure(key in manifest, f"export-manifest missing {key}")

    ensure(isinstance(manifest.get("display_name"), str) and manifest["display_name"].strip(), "export-manifest missing display_name")
    ensure(expect_path(manifest, "child_skill_dir") == child.resolve(), "export-manifest child_skill_dir mismatch")
    ensure(expect_path(manifest, "launch_cn") == launch_cn_path.resolve(), "export-manifest launch_cn mismatch")
    ensure(expect_path(manifest, "launch_en") == launch_en_path.resolve(), "export-manifest launch_en mismatch")

    child_zip = expect_path(manifest, "child_skill_zip")
    ensure(child_zip.name == "skill.zip", "export-manifest child_skill_zip must point to skill.zip")
    expect_path(manifest, "persona")
    expect_path(manifest, "report")
    expect_path(manifest, "kernel")
    expect_path(manifest, "memory")
    expect_path(manifest, "micro")

    user_guide_zh = expect_path(manifest, "user_guide_zh")
    user_guide_en = expect_path(manifest, "user_guide_en")
    install_readiness_json = expect_path(manifest, "install_readiness_json")
    install_readiness_md = expect_path(manifest, "install_readiness_md")
    delivery_handoff = expect_path(manifest, "delivery_handoff")
    ensure(
        load_text(user_guide_zh) == load_text(child / "assets/README-user.zh-CN.md"),
        "export-manifest user_guide_zh does not match child skill user guide",
    )
    ensure(
        load_text(user_guide_en) == load_text(child / "assets/README-user.en.md"),
        "export-manifest user_guide_en does not match child skill user guide",
    )
    install_readiness = load_json(install_readiness_json)
    ensure(install_readiness.get("readiness_status") in {"validated", "warning"}, "export install readiness json missing readiness_status")
    ensure("Install Readiness" in load_text(install_readiness_md), "export install readiness markdown missing expected title")
    ensure("交付页" in load_text(delivery_handoff), "export delivery handoff missing expected title")

    yaml_text = load_text(child / "agents/openai.yaml")
    match = re.search(r'display_name:\s*"([^"]+)"', yaml_text)
    ensure(match is not None, "agents/openai.yaml missing display_name")
    ensure(match.group(1) == manifest["display_name"], "export-manifest display_name does not match agents/openai.yaml")


def validate_refresh_manifest(manifest_path: Path, child: Path, launch_cn_path: Path, launch_en_path: Path, source: dict) -> None:
    manifest = load_json(manifest_path)
    required_keys = [
        "existing_child_skill",
        "patch_file",
        "memory",
        "kernel",
        "report",
        "micro",
        "launch_cn",
        "launch_en",
        "refresh_changelog",
        "refresh_history_view",
        "refresh_dimensions_json",
        "refresh_dimensions_md",
        "install_readiness_json",
        "install_readiness_md",
        "delivery_handoff",
        "refreshed_child_skill",
        "refreshed_zip",
    ]
    for key in required_keys:
        ensure(key in manifest, f"refresh-manifest missing {key}")

    ensure(expect_path(manifest, "refreshed_child_skill") == child.resolve(), "refresh-manifest refreshed_child_skill mismatch")
    ensure(expect_path(manifest, "launch_cn") == launch_cn_path.resolve(), "refresh-manifest launch_cn mismatch")
    ensure(expect_path(manifest, "launch_en") == launch_en_path.resolve(), "refresh-manifest launch_en mismatch")

    refreshed_zip = expect_path(manifest, "refreshed_zip")
    ensure(refreshed_zip.name == "skill.zip", "refresh-manifest refreshed_zip must point to skill.zip")
    existing_child = expect_path(manifest, "existing_child_skill")
    patch_file = expect_path(manifest, "patch_file")
    expect_path(manifest, "memory")
    expect_path(manifest, "kernel")
    expect_path(manifest, "report")
    expect_path(manifest, "micro")
    changelog = expect_path(manifest, "refresh_changelog")
    history_view = expect_path(manifest, "refresh_history_view")
    dimensions_json = expect_path(manifest, "refresh_dimensions_json")
    dimensions_md = expect_path(manifest, "refresh_dimensions_md")
    install_readiness_json = expect_path(manifest, "install_readiness_json")
    install_readiness_md = expect_path(manifest, "install_readiness_md")
    delivery_handoff = expect_path(manifest, "delivery_handoff")
    ensure(changelog.name == "refresh-changelog.zh-CN.md", "refresh-manifest refresh_changelog must point to refresh-changelog.zh-CN.md")
    ensure(history_view.name == "refresh-history.zh-CN.md", "refresh-manifest refresh_history_view must point to refresh-history.zh-CN.md")
    ensure(dimensions_json.name == "refresh-dimensions.json", "refresh-manifest refresh_dimensions_json must point to refresh-dimensions.json")
    ensure(dimensions_md.name == "refresh-dimensions.zh-CN.md", "refresh-manifest refresh_dimensions_md must point to refresh-dimensions.zh-CN.md")
    ensure("本轮 Refresh Changelog" in load_text(changelog), "refresh changelog missing expected title")
    ensure("Refresh History" in load_text(history_view), "refresh history view missing expected title")
    dimension_payload = load_json(dimensions_json)
    ensure(isinstance(dimension_payload.get("dimensions", []), list), "refresh dimensions json missing dimensions list")
    if dimension_payload.get("dimensions"):
        ensure(
            all(isinstance(item.get("trajectory_class"), str) and item["trajectory_class"] for item in dimension_payload["dimensions"]),
            "refresh dimensions json missing trajectory_class in one or more entries",
        )
    ensure("本轮变化维度说明" in load_text(dimensions_md), "refresh dimensions markdown missing expected title")
    install_readiness = load_json(install_readiness_json)
    ensure(install_readiness.get("readiness_status") in {"validated", "warning"}, "refresh install readiness json missing readiness_status")
    ensure("Install Readiness" in load_text(install_readiness_md), "refresh install readiness markdown missing expected title")
    ensure("交付页" in load_text(delivery_handoff), "refresh delivery handoff missing expected title")

    ensure(existing_child != child.resolve(), "refresh-manifest existing_child_skill should not equal refreshed child skill path")
    refresh_history = source.get("refresh_history", [])
    ensure(refresh_history, "refresh-manifest requires source-ledger refresh_history to be non-empty")
    latest = refresh_history[-1]
    ensure(Path(latest["patch_file"]).resolve() == patch_file, "refresh-manifest patch_file does not match latest refresh_history patch_file")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--child-skill", required=True)
    parser.add_argument("--launch-cn", required=True)
    parser.add_argument("--launch-en", required=True)
    parser.add_argument("--export-manifest")
    parser.add_argument("--refresh-manifest")
    args = parser.parse_args()
    ensure(not (args.export_manifest and args.refresh_manifest), "pass either --export-manifest or --refresh-manifest, not both")

    child = Path(args.child_skill)
    ensure(child.exists(), f"child skill not found: {child}")

    memory = load_json(child / "references/memory-snapshot.json")
    kernel = load_json(child / "references/agent-kernel.json")
    micro = load_json(child / "references/micro-calibration-questions.json")
    source = load_json(child / "references/source-ledger.json")
    child_launch_cn_path = child / "references/launch-sheet.zh-CN.md"
    child_launch_en_path = child / "references/launch-sheet.en.md"
    method_transparency_path = child / "references/method-transparency.zh-CN.md"

    ensure(bool(memory.get("identity_summary")), "memory-snapshot.json missing identity_summary")
    ensure(isinstance(memory.get("priority_rules"), list) and memory["priority_rules"], "memory-snapshot.json missing priority_rules")
    ensure(isinstance(memory.get("risk_rules"), list) and memory["risk_rules"], "memory-snapshot.json missing risk_rules")
    ensure(bool(kernel.get("identity_summary")), "agent-kernel.json missing identity_summary")
    ensure(isinstance(micro.get("questions"), list), "micro-calibration-questions.json missing questions list")
    validate_micro_questions(micro)
    ensure(method_transparency_path.exists(), "child skill missing method-transparency.zh-CN.md")

    launch_cn_path = Path(args.launch_cn)
    launch_en_path = Path(args.launch_en)
    launch_cn = load_text(launch_cn_path)
    launch_en = load_text(launch_en_path)
    child_launch_cn = load_text(child_launch_cn_path)
    child_launch_en = load_text(child_launch_en_path)

    ensure("数字认知分身" in launch_cn or "数字分身" in launch_cn, "Chinese launch sheet missing expected anchor text")
    ensure("digital cognitive proxy" in launch_en.lower(), "English launch sheet missing expected anchor text")
    ensure(not contains_cjk(launch_en), "English launch sheet still contains Chinese text")
    ensure(launch_cn == child_launch_cn, "Chinese launch sheet does not match child skill copy")
    ensure(launch_en == child_launch_en, "English launch sheet does not match child skill copy")
    ensure(memory["identity_summary"].strip() in launch_cn, "Chinese launch sheet missing memory identity_summary anchor")
    ensure(kernel["identity_summary"].strip() in launch_cn, "Chinese launch sheet missing kernel identity_summary anchor")

    validate_source_ledger(source, launch_cn_path, launch_en_path)
    validate_child_scripts_compile(child)

    skill_md = load_text(child / "SKILL.md")
    ensure("mirror-chat" in skill_md and "decision-review" in skill_md, "child SKILL.md missing primary modes")
    ensure("导出最新版" in skill_md, "child SKILL.md missing export trigger examples")
    ensure("export handoff" in skill_md.lower(), "child SKILL.md missing export handoff wording")
    ensure(
        "parent skill" in skill_md.lower() or "父 skill" in skill_md,
        "child SKILL.md must clarify that packaged rebuilds happen in the parent skill or surrounding workflow",
    )
    ensure("method-transparency" in skill_md.lower(), "child SKILL.md missing method transparency reference")

    user_guide_zh = load_text(child / "assets/README-user.zh-CN.md")
    user_guide_en = load_text(child / "assets/README-user.en.md")
    ensure("导出最新版" in user_guide_zh, "Chinese user guide missing export handoff guidance")
    ensure("母 skill" in user_guide_zh or "外部工作流" in user_guide_zh, "Chinese user guide missing parent workflow clarification")
    ensure("export handoff" in user_guide_en.lower(), "English user guide missing export handoff guidance")
    ensure(not contains_cjk(user_guide_en), "English user guide still contains Chinese text")
    ensure(
        "parent skill" in user_guide_en.lower() or "surrounding workflow" in user_guide_en.lower(),
        "English user guide missing parent workflow clarification",
    )
    refresh_changelog_path = child / "references/refresh-changelog.zh-CN.md"
    if refresh_changelog_path.exists():
        ensure("本轮 Refresh Changelog" in load_text(refresh_changelog_path), "child refresh changelog missing expected title")
    refresh_history_path = child / "references/refresh-history.zh-CN.md"
    if refresh_history_path.exists():
        ensure("Refresh History" in load_text(refresh_history_path), "child refresh history missing expected title")
    refresh_dimensions_json_path = child / "references/refresh-dimensions.json"
    if refresh_dimensions_json_path.exists():
        ensure(isinstance(load_json(refresh_dimensions_json_path).get("dimensions", []), list), "child refresh dimensions json missing dimensions list")
    refresh_dimensions_md_path = child / "references/refresh-dimensions.zh-CN.md"
    if refresh_dimensions_md_path.exists():
        ensure("本轮变化维度说明" in load_text(refresh_dimensions_md_path), "child refresh dimensions markdown missing expected title")

    if args.export_manifest:
        validate_export_manifest(Path(args.export_manifest), child, launch_cn_path, launch_en_path)
    if args.refresh_manifest:
        validate_refresh_manifest(Path(args.refresh_manifest), child, launch_cn_path, launch_en_path, source)

    print("[OK] avatar outputs validated")


if __name__ == "__main__":
    main()
