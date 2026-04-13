#!/usr/bin/env python3
"""Run the fixed verification rail for Phase 1.5 work."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def ensure(path: Path, label: str) -> dict[str, Any]:
    return {
        "label": label,
        "path": str(path.resolve()),
        "exists": path.exists(),
    }


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_markdown(path: Path, payload: dict[str, Any]) -> None:
    lines: list[str] = []
    lines.append("# Phase 1.5 自动状态")
    lines.append("")
    lines.append("## 0. 结论")
    lines.append(f"- 当前阶段：{payload['phase']}")
    lines.append(f"- 当前建议下一步：{payload['next_step']}")
    lines.append("")
    lines.append("## 1. 步骤状态")
    for item in payload["steps"]:
        lines.append(f"### {item['id']} {item['name']}")
        lines.append(f"- 状态：{item['status']}")
        lines.append(f"- 停止条件：{item['gate']}")
    lines.append("")
    lines.append("## 2. 关键产物检查")
    for check in payload["artifacts"]:
        status = "OK" if check["exists"] else "MISSING"
        lines.append(f"- {status} {check['label']}：`{check['path']}`")
    if payload.get("trajectory_sample"):
        lines.append("")
        lines.append("## 3. 当前触发到的趋势判断样例")
        sample = payload["trajectory_sample"]
        lines.append(f"- 维度：{sample['label_zh']}")
        lines.append(f"- 趋势判断：{sample['trajectory_class_zh']}")
        lines.append(f"- 触发原因：{sample['trajectory_reason']}")
    if payload.get("release_download_status"):
        lines.append("")
        lines.append("## 4. 公开发布包")
        lines.append(f"- 状态：{payload['release_download_status']}")
        lines.append("- 覆盖：codex-build-skill / `.skill` / 对话框直传 `.md` / gpt-builder-package / chat-lite-package / examples/codex-live-skill")
    if payload.get("qa_acceptance_status"):
        lines.append("")
        lines.append("## 5. QA 验收工作区")
        lines.append(f"- 状态：{payload['qa_acceptance_status']}")
        lines.append("- 覆盖：codex-build-acceptance-workspace / codex-live-acceptance-workspace / gpt-builder-acceptance-workspace / chat-acceptance-workspace")
        lines.append("- Codex 线同时记录目录包体验、`.skill` 导入体验、对话框 `.md` 直传体验")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--display-name", default="数字分身")
    args = parser.parse_args()

    root = Path(args.skill_root)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    demo_out = out / "demo"
    round2_out = demo_out / "refresh-round-2"
    build_cache = out / "_build"
    channel_packs_out = build_cache / "channel-packs"
    release_downloads_out = out / "release-downloads"
    public_release_out = out / "public-release" / "self-distillation-user-package"
    acceptance_workspaces_out = out / "qa-acceptance-workspaces"
    cn_user_root = root / "out" / "用户下载包" / "self-distillation用户版"
    cn_experiment_root = root / "out" / "实验入口"
    status_json = out / "phase15-status.json"
    status_md = out / "phase15-status.zh-CN.md"

    run([sys.executable, str(root / "scripts/check_environment.py")])
    run([sys.executable, str(root / "scripts/run_demo_pipeline.py"), "--skill-root", str(root), "--out-dir", str(demo_out), "--display-name", args.display_name])
    run([
        sys.executable,
        str(root / "scripts/build_refresh_patch.py"),
        "--child-skill",
        str(demo_out / "refresh" / "refreshed-child-skill"),
        "--new-material-json",
        str(root / "assets/samples/sample_new_material_round2.json"),
        "--answered-calibration-json",
        str(root / "assets/samples/sample_answered_calibration_round2.json"),
        "--out",
        str(round2_out / "refresh-patch.json"),
    ])
    run([
        sys.executable,
        str(root / "scripts/refresh_avatar_bundle.py"),
        "--skill-root",
        str(root),
        "--existing-child-skill",
        str(demo_out / "refresh" / "refreshed-child-skill"),
        "--patch-json",
        str(round2_out / "refresh-patch.json"),
        "--out-workdir",
        str(round2_out),
        "--display-name",
        args.display_name,
    ])
    run([
        sys.executable,
        str(root / "scripts/build_channel_packs.py"),
        "--child-skill",
        str(round2_out / "refreshed-child-skill"),
        "--out-dir",
        str(channel_packs_out),
    ])
    run([
        sys.executable,
        str(root / "scripts/validate_channel_packs.py"),
        "--packs-dir",
        str(channel_packs_out),
    ])
    run([
        sys.executable,
        str(root / "scripts/build_release_downloads.py"),
        "--skill-root",
        str(root),
        "--example-child-skill",
        str(round2_out / "refreshed-child-skill"),
        "--out-dir",
        str(release_downloads_out),
    ])
    run([
        sys.executable,
        str(root / "scripts/validate_release_downloads.py"),
        "--release-dir",
        str(release_downloads_out),
    ])
    run([
        sys.executable,
        str(root / "scripts/build_user_release_package.py"),
        "--release-dir",
        str(release_downloads_out),
        "--out-dir",
        str(public_release_out),
        "--entry-root",
        str(root / "out"),
    ])
    run([
        sys.executable,
        str(root / "scripts/build_acceptance_workspaces.py"),
        "--release-dir",
        str(release_downloads_out),
        "--out-dir",
        str(acceptance_workspaces_out),
        "--repo-root",
        str(root),
    ])
    run([
        sys.executable,
        str(root / "scripts/validate_acceptance_workspaces.py"),
        "--workspaces-dir",
        str(acceptance_workspaces_out),
    ])

    artifacts = [
        ensure(demo_out / "refresh" / "refresh-history.zh-CN.md", "single-round refresh history"),
        ensure(round2_out / "refresh-history.zh-CN.md", "two-round refresh history"),
        ensure(demo_out / "refresh" / "refresh-dimensions.json", "single-round dimension json"),
        ensure(demo_out / "refresh" / "refresh-dimensions.zh-CN.md", "single-round dimension markdown"),
        ensure(round2_out / "refresh-dimensions.json", "two-round dimension json"),
        ensure(round2_out / "refresh-dimensions.zh-CN.md", "two-round dimension markdown"),
        ensure(round2_out / "refresh-manifest.json", "two-round refresh manifest"),
        ensure(round2_out / "refreshed-child-skill" / "references" / "refresh-history.zh-CN.md", "child skill refresh history"),
        ensure(round2_out / "refreshed-child-skill" / "references" / "refresh-dimensions.json", "child skill refresh dimensions json"),
        ensure(round2_out / "refreshed-child-skill" / "references" / "refresh-dimensions.zh-CN.md", "child skill refresh dimensions markdown"),
        ensure(demo_out / "export" / "install-readiness.json", "export install readiness json"),
        ensure(demo_out / "export" / "install-readiness.zh-CN.md", "export install readiness markdown"),
        ensure(demo_out / "export" / "delivery-handoff.zh-CN.md", "export delivery handoff"),
        ensure(round2_out / "install-readiness.json", "refresh install readiness json"),
        ensure(round2_out / "install-readiness.zh-CN.md", "refresh install readiness markdown"),
        ensure(round2_out / "delivery-handoff.zh-CN.md", "refresh delivery handoff"),
        ensure(release_downloads_out / "DOWNLOAD-START.zh-CN.md", "release download start"),
        ensure(release_downloads_out / "codex-build-skill" / "SKILL.md", "release codex build skill"),
        ensure(release_downloads_out / "gpt-builder-package" / "README-START.zh-CN.md", "release gpt start"),
        ensure(release_downloads_out / "chat-lite-package" / "README-START.zh-CN.md", "release chat start"),
        ensure(release_downloads_out / "examples" / "codex-live-skill" / "README-START.zh-CN.md", "release codex live example"),
        ensure(release_downloads_out / "release-manifest.json", "release manifest"),
        ensure(release_downloads_out / "release-validation.json", "release validation"),
        ensure(release_downloads_out / "self-distillation-codex-build.zip", "release codex build zip"),
        ensure(release_downloads_out / "self-distillation-codex-build.skill", "release codex build skill archive"),
        ensure(release_downloads_out / "self-distillation-codex-build-dialog.zh-CN.md", "release codex build dialog markdown"),
        ensure(release_downloads_out / "self-distillation-codex-live-example.zip", "release codex live example zip"),
        ensure(release_downloads_out / "self-distillation-codex-live-example.skill", "release codex live example skill archive"),
        ensure(release_downloads_out / "self-distillation-codex-live-example-dialog.zh-CN.md", "release codex live example dialog markdown"),
        ensure(release_downloads_out / "self-distillation-gpt-builder.zip", "release gpt zip"),
        ensure(release_downloads_out / "self-distillation-chat-lite.zip", "release chat zip"),
        ensure(release_downloads_out / "self-distillation-release-bundle.zip", "release bundle zip"),
        ensure(public_release_out / "README.md", "public release readme"),
        ensure(public_release_out / "DISCLAIMER.zh-CN.md", "public release disclaimer"),
        ensure(public_release_out / "LICENSE", "public release license"),
        ensure(public_release_out / "self-distillation（Claude&GPT通用）.skill", "public release skill archive"),
        ensure(public_release_out / "self-distillation集成版（Gemini及其他AI工具通用）.md", "public release dialog markdown"),
        ensure(root / "out" / "README-START.zh-CN.md", "cn portal root start"),
        ensure(cn_user_root / "README.md", "cn user package readme"),
        ensure(cn_user_root / "self-distillation（Claude&GPT通用）.skill", "cn user package skill archive"),
        ensure(cn_experiment_root / "README-START.zh-CN.md", "cn experiment root start"),
        ensure(cn_experiment_root / "母skill真实体验" / "SKILL.md", "cn build experiment entry"),
        ensure(cn_experiment_root / "子skill运行示例" / "SKILL.md", "cn live experiment entry"),
        ensure(acceptance_workspaces_out / "START-HERE.zh-CN.md", "qa root start-here"),
        ensure(acceptance_workspaces_out / "ACCEPTANCE-SUMMARY.zh-CN.md", "qa acceptance summary"),
        ensure(acceptance_workspaces_out / "codex-build-acceptance-workspace" / "START-HERE.zh-CN.md", "codex build acceptance start-here"),
        ensure(acceptance_workspaces_out / "codex-live-acceptance-workspace" / "START-HERE.zh-CN.md", "codex live acceptance start-here"),
        ensure(acceptance_workspaces_out / "gpt-builder-acceptance-workspace" / "START-HERE.zh-CN.md", "gpt acceptance start-here"),
        ensure(acceptance_workspaces_out / "chat-acceptance-workspace" / "START-HERE.zh-CN.md", "chat acceptance start-here"),
        ensure(acceptance_workspaces_out / "codex-build-acceptance-workspace" / "package-under-test" / "codex-build-skill" / "SKILL.md", "codex build package under test"),
        ensure(acceptance_workspaces_out / "codex-build-acceptance-workspace" / "single-file" / "self-distillation-codex-build.skill", "codex build single-file skill"),
        ensure(acceptance_workspaces_out / "codex-build-acceptance-workspace" / "single-file" / "self-distillation-codex-build-dialog.zh-CN.md", "codex build single-file dialog"),
        ensure(acceptance_workspaces_out / "codex-live-acceptance-workspace" / "package-under-test" / "codex-live-skill" / "SKILL.md", "codex live package under test"),
        ensure(acceptance_workspaces_out / "codex-live-acceptance-workspace" / "single-file" / "self-distillation-codex-live-example.skill", "codex live single-file skill"),
        ensure(acceptance_workspaces_out / "codex-live-acceptance-workspace" / "single-file" / "self-distillation-codex-live-example-dialog.zh-CN.md", "codex live single-file dialog"),
        ensure(acceptance_workspaces_out / "gpt-builder-acceptance-workspace" / "package-under-test" / "gpt-builder-package" / "README-START.zh-CN.md", "gpt package under test"),
        ensure(acceptance_workspaces_out / "chat-acceptance-workspace" / "package-under-test" / "chat-lite-package" / "README-START.zh-CN.md", "chat package under test"),
        ensure(acceptance_workspaces_out / "acceptance-workspace-validation.json", "qa acceptance validation"),
    ]

    artifact_exists = {item["label"]: item["exists"] for item in artifacts}

    def has_all(labels: list[str]) -> bool:
        return all(artifact_exists.get(label, False) for label in labels)

    p15_1_done = has_all([
        "single-round refresh history",
        "two-round refresh history",
        "child skill refresh history",
    ])
    p15_2_done = has_all([
        "single-round dimension json",
        "single-round dimension markdown",
        "two-round dimension json",
        "two-round dimension markdown",
        "child skill refresh dimensions json",
        "child skill refresh dimensions markdown",
    ])
    trajectory_sample = None
    round2_dimension_json = round2_out / "refresh-dimensions.json"
    p15_3_done = False
    if round2_dimension_json.exists():
        payload_json = json.loads(round2_dimension_json.read_text(encoding="utf-8"))
        for item in payload_json.get("dimensions", []):
            if (
                isinstance(item, dict)
                and isinstance(item.get("trajectory_class"), str)
                and item.get("trajectory_class") in {"converging", "return_to_parent"}
                and int(item.get("previous_occurrences", 0)) >= 1
            ):
                trajectory_sample = {
                    "label_zh": item.get("label_zh", "未知维度"),
                    "trajectory_class_zh": item.get("trajectory_class_zh", item["trajectory_class"]),
                    "trajectory_reason": item.get("trajectory_reason", ""),
                }
                p15_3_done = True
                break
    p15_4_done = has_all([
        "export install readiness json",
        "export install readiness markdown",
        "export delivery handoff",
        "refresh install readiness json",
        "refresh install readiness markdown",
        "refresh delivery handoff",
    ])
    release_done = has_all([
        "release download start",
        "release codex build skill",
        "release gpt start",
        "release chat start",
        "release codex live example",
        "release manifest",
        "release validation",
        "release codex build zip",
        "release codex build skill archive",
        "release codex build dialog markdown",
        "release codex live example zip",
        "release codex live example skill archive",
        "release codex live example dialog markdown",
        "release gpt zip",
        "release chat zip",
        "release bundle zip",
        "public release readme",
        "public release disclaimer",
        "public release license",
        "public release skill archive",
        "public release dialog markdown",
        "cn portal root start",
        "cn user package readme",
        "cn user package skill archive",
        "cn experiment root start",
        "cn build experiment entry",
        "cn live experiment entry",
    ])
    workspace_done = has_all([
        "qa root start-here",
        "qa acceptance summary",
        "codex build acceptance start-here",
        "codex live acceptance start-here",
        "gpt acceptance start-here",
        "chat acceptance start-here",
        "codex build package under test",
        "codex build single-file skill",
        "codex build single-file dialog",
        "codex live package under test",
        "codex live single-file skill",
        "codex live single-file dialog",
        "gpt package under test",
        "chat package under test",
        "qa acceptance validation",
    ])

    payload = {
        "phase": "Phase 1.5",
        "next_step": (
            "Phase 1.5 可宣布收束，并可进入人工验收"
            if p15_1_done and p15_2_done and p15_3_done and p15_4_done and release_done and workspace_done
            else "修复 QA 验收工作区自洽性"
            if p15_1_done and p15_2_done and p15_3_done and p15_4_done and release_done
            else "修复公开发布包"
            if p15_1_done and p15_2_done and p15_3_done and p15_4_done
            else "P1.5-4 真实安装验证与交付体验"
            if p15_1_done and p15_2_done and p15_3_done
            else "P1.5-3 短期波动 vs 长期结构变化的区分"
            if p15_1_done and p15_2_done
            else "修复当前缺失产物"
        ),
        "steps": [
            {
                "id": "P1.5-1",
                "name": "refresh history 用户可读视图",
                "status": "completed" if p15_1_done else "incomplete",
                "gate": "history 视图已进入 refresh 默认产物并完成两轮 smoke",
            },
            {
                "id": "P1.5-2",
                "name": "本轮变化维度说明结构化",
                "status": "completed" if p15_2_done else "incomplete",
                "gate": "dimensions json / markdown 已进入 refresh 默认产物",
            },
            {
                "id": "P1.5-3",
                "name": "短期波动 vs 长期结构变化区分",
                "status": "completed" if p15_3_done else "pending",
                "gate": "系统能给出更像短期波动 / 连续收敛 / 建议回母 skill 三类判断之一",
            },
            {
                "id": "P1.5-4",
                "name": "真实安装验证与交付体验",
                "status": "completed" if p15_4_done else "pending",
                "gate": "安装验证路径与导出边界说明已经被真实写清",
            },
        ],
        "artifacts": artifacts,
        "trajectory_sample": trajectory_sample,
        "release_download_status": "completed" if release_done else "incomplete",
        "qa_acceptance_status": "completed" if workspace_done else "incomplete",
    }

    write_json(status_json, payload)
    write_markdown(status_md, payload)
    print(f"[OK] wrote {status_json}")
    print(f"[OK] wrote {status_md}")


if __name__ == "__main__":
    main()
