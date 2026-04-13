#!/usr/bin/env python3
"""Refresh an exported child avatar skill after new material and answered calibration.

This script is deterministic on purpose. It merges a manual patch packet into the existing
memory/kernel/report bundle, rebuilds launch sheets, regenerates the child skill, and packages a
new skill.zip.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from build_avatar_skill import build_avatar_skill


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def merge_dict(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge_dict(base[key], value)
        else:
            base[key] = value
    return base


def append_unique(items: list[str], more: list[str]) -> list[str]:
    seen = set(items)
    out = list(items)
    for item in more:
        if item not in seen:
            out.append(item)
            seen.add(item)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", required=True)
    parser.add_argument("--existing-child-skill", required=True)
    parser.add_argument("--patch-json", required=True)
    parser.add_argument("--out-workdir", required=True)
    parser.add_argument("--display-name", default="数字分身")
    args = parser.parse_args()

    skill_root = Path(args.skill_root)
    child = Path(args.existing_child_skill)
    patch = load_json(Path(args.patch_json))
    out_workdir = Path(args.out_workdir)
    refreshed = out_workdir / "refreshed-child-skill"
    child_dist = out_workdir / "child-dist"
    launch_cn = out_workdir / "launch-sheet.zh-CN.md"
    launch_en = out_workdir / "launch-sheet.en.md"
    memory_out = out_workdir / "memory-snapshot.json"
    kernel_out = out_workdir / "agent-kernel.json"
    report_out = out_workdir / "mirror-report.zh-CN.md"
    micro_out = out_workdir / "micro-calibration-questions.json"
    source_out = out_workdir / "source-ledger.json"
    manifest_out = out_workdir / "refresh-manifest.json"
    changelog_out = out_workdir / "refresh-changelog.zh-CN.md"
    history_out = out_workdir / "refresh-history.zh-CN.md"
    dimension_json_out = out_workdir / "refresh-dimensions.json"
    dimension_md_out = out_workdir / "refresh-dimensions.zh-CN.md"
    install_readiness_json = out_workdir / "install-readiness.json"
    install_readiness_md = out_workdir / "install-readiness.zh-CN.md"
    delivery_handoff = out_workdir / "delivery-handoff.zh-CN.md"

    memory = load_json(child / "references/memory-snapshot.json")
    kernel = load_json(child / "references/agent-kernel.json")
    micro = load_json(child / "references/micro-calibration-questions.json")
    source = load_json(child / "references/source-ledger.json")
    report_text = (child / "references/mirror-report.zh-CN.md").read_text(encoding="utf-8")

    memory_updates = patch.get("memory_updates", {})
    kernel_updates = patch.get("kernel_updates", {})
    merge_dict(memory, memory_updates)
    merge_dict(kernel, kernel_updates)

    if "uncertain_areas_add" in patch:
        memory["uncertain_areas"] = append_unique(memory.get("uncertain_areas", []), patch["uncertain_areas_add"])
    if "priority_rules_add" in patch:
        memory["priority_rules"] = append_unique(memory.get("priority_rules", []), patch["priority_rules_add"])
    if "risk_rules_add" in patch:
        memory["risk_rules"] = append_unique(memory.get("risk_rules", []), patch["risk_rules_add"])
    if "update_prompts_add" in patch:
        memory["update_prompts"] = append_unique(memory.get("update_prompts", []), patch["update_prompts_add"])
    if "micro_questions" in patch:
        micro["questions"] = patch["micro_questions"]
    if "micro_policy" in patch:
        micro["policy"] = patch["micro_policy"]

    if patch.get("identity_summary_append"):
        memory["identity_summary"] = (
            memory.get("identity_summary", "").rstrip() + "\n" + patch["identity_summary_append"].strip()
        ).strip()
        kernel["identity_summary"] = memory["identity_summary"]

    report_append = patch.get("report_append_zh")
    if report_append:
        report_text = report_text.rstrip() + "\n\n---\n\n## 本轮刷新补记\n" + report_append.strip() + "\n"

    dump_json(memory, memory_out)
    dump_json(kernel, kernel_out)
    dump_json(micro, micro_out)
    report_out.write_text(report_text, encoding="utf-8")

    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/generate_refresh_changelog.py"),
            "--existing-child-skill",
            str(child),
            "--patch-json",
            str(Path(args.patch_json)),
            "--memory-after",
            str(memory_out),
            "--kernel-after",
            str(kernel_out),
            "--out",
            str(changelog_out),
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/generate_refresh_dimensions.py"),
            "--existing-child-skill",
            str(child),
            "--patch-json",
            str(Path(args.patch_json)),
            "--memory-after",
            str(memory_out),
            "--kernel-after",
            str(kernel_out),
            "--out-json",
            str(dimension_json_out),
            "--out-md",
            str(dimension_md_out),
        ],
        check=True,
    )
    dimension_payload = load_json(dimension_json_out)

    refresh_history = source.get("refresh_history", [])
    dimension_labels = [
        str(item.get("label_zh"))
        for item in dimension_payload.get("dimensions", [])
        if isinstance(item, dict) and str(item.get("label_zh", "")).strip()
    ]
    trajectory_labels = [
        str(item.get("trajectory_class_zh"))
        for item in dimension_payload.get("dimensions", [])
        if isinstance(item, dict) and str(item.get("trajectory_class_zh", "")).strip()
    ]
    refresh_history.append(
        {
            "round": len(refresh_history) + 1,
            "applied_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "patch_file": str(Path(args.patch_json).resolve()),
            "summary": patch.get("summary_zh", "manual refresh patch applied"),
            "new_material": patch.get("new_material", []),
            "new_material_count": int(patch.get("build_meta", {}).get("source_new_material_count", len(patch.get("new_material", [])))),
            "answered_calibration_count": int(patch.get("build_meta", {}).get("answered_calibration_count", 0)),
            "refresh_changelog": str(changelog_out.resolve()),
            "refresh_dimensions_json": str(dimension_json_out.resolve()),
            "refresh_dimensions_md": str(dimension_md_out.resolve()),
            "changed_dimensions": dimension_labels,
            "trajectory_labels": trajectory_labels,
        }
    )
    source["refresh_history"] = refresh_history
    dump_json(source, source_out)

    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/generate_refresh_history.py"),
            "--source-ledger",
            str(source_out),
            "--out",
            str(history_out),
        ],
        check=True,
    )

    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/build_launch_doc.py"),
            "--memory",
            str(memory_out),
            "--kernel",
            str(kernel_out),
            "--out-cn",
            str(launch_cn),
            "--out-en",
            str(launch_en),
        ],
        check=True,
    )

    build_avatar_skill(memory_out, kernel_out, report_out, micro_out, launch_cn, launch_en, refreshed, display_name=args.display_name)
    shutil.copyfile(source_out, refreshed / "references/source-ledger.json")
    shutil.copyfile(changelog_out, refreshed / "references/refresh-changelog.zh-CN.md")
    shutil.copyfile(history_out, refreshed / "references/refresh-history.zh-CN.md")
    shutil.copyfile(dimension_json_out, refreshed / "references/refresh-dimensions.json")
    shutil.copyfile(dimension_md_out, refreshed / "references/refresh-dimensions.zh-CN.md")

    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/package_avatar_skill.py"),
            "--skill-dir",
            str(refreshed),
            "--out-dir",
            str(child_dist),
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/validate_skill_zip_install.py"),
            "--zip-path",
            str(child_dist / "skill.zip"),
            "--child-skill-dir",
            str(refreshed),
            "--out-json",
            str(install_readiness_json),
            "--out-md",
            str(install_readiness_md),
        ],
        check=True,
    )
    manifest_out.write_text(
        json.dumps(
            {
                "existing_child_skill": str(child.resolve()),
                "patch_file": str(Path(args.patch_json).resolve()),
                "memory": str(memory_out.resolve()),
                "kernel": str(kernel_out.resolve()),
                "report": str(report_out.resolve()),
                "micro": str(micro_out.resolve()),
                "launch_cn": str(launch_cn.resolve()),
                "launch_en": str(launch_en.resolve()),
                "refresh_changelog": str(changelog_out.resolve()),
                "refresh_history_view": str(history_out.resolve()),
                "refresh_dimensions_json": str(dimension_json_out.resolve()),
                "refresh_dimensions_md": str(dimension_md_out.resolve()),
                "install_readiness_json": str(install_readiness_json.resolve()),
                "install_readiness_md": str(install_readiness_md.resolve()),
                "refreshed_child_skill": str(refreshed.resolve()),
                "refreshed_zip": str((child_dist / "skill.zip").resolve()),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/generate_delivery_handoff.py"),
            "--mode",
            "refresh",
            "--manifest",
            str(manifest_out),
            "--install-readiness-json",
            str(install_readiness_json),
            "--out",
            str(delivery_handoff),
        ],
        check=True,
    )
    manifest_out.write_text(
        json.dumps(
            {
                "existing_child_skill": str(child.resolve()),
                "patch_file": str(Path(args.patch_json).resolve()),
                "memory": str(memory_out.resolve()),
                "kernel": str(kernel_out.resolve()),
                "report": str(report_out.resolve()),
                "micro": str(micro_out.resolve()),
                "launch_cn": str(launch_cn.resolve()),
                "launch_en": str(launch_en.resolve()),
                "refresh_changelog": str(changelog_out.resolve()),
                "refresh_history_view": str(history_out.resolve()),
                "refresh_dimensions_json": str(dimension_json_out.resolve()),
                "refresh_dimensions_md": str(dimension_md_out.resolve()),
                "install_readiness_json": str(install_readiness_json.resolve()),
                "install_readiness_md": str(install_readiness_md.resolve()),
                "delivery_handoff": str(delivery_handoff.resolve()),
                "refreshed_child_skill": str(refreshed.resolve()),
                "refreshed_zip": str((child_dist / "skill.zip").resolve()),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    subprocess.run(
        [
            sys.executable,
            str(skill_root / "scripts/validate_avatar_outputs.py"),
            "--child-skill",
            str(refreshed),
            "--launch-cn",
            str(launch_cn),
            "--launch-en",
            str(launch_en),
            "--refresh-manifest",
            str(manifest_out),
        ],
        check=True,
    )
    print(f"[OK] refreshed child skill at {refreshed}")
    print(f"[OK] wrote packaged child skill to {child_dist / 'skill.zip'}")


if __name__ == "__main__":
    main()
