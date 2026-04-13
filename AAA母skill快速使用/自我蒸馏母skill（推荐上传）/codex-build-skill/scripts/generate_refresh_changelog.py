#!/usr/bin/env python3
"""Generate a user-facing Chinese changelog for refresh-avatar runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def append_diff(before: Iterable[str], after: Iterable[str]) -> list[str]:
    before_set = {str(x) for x in before}
    return [str(x) for x in after if str(x) not in before_set]


def changed_pairs(before: dict[str, Any], after: dict[str, Any]) -> list[tuple[str, Any, Any]]:
    keys = set(before) | set(after)
    out: list[tuple[str, Any, Any]] = []
    for key in sorted(keys):
        if before.get(key) != after.get(key):
            out.append((key, before.get(key), after.get(key)))
    return out


def summarize_changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    labels = {
        "material_preference": "材料偏好",
        "language": "语言",
        "chat_mode": "聊天模式",
    }
    lines: list[str] = []
    for key, old, new in changed_pairs(before, after):
        label = labels.get(key, key)
        lines.append(f"- {label}：从 `{old}` 调整为 `{new}`。")
    return lines


def stable_anchor_lines(memory_before: dict[str, Any], memory_after: dict[str, Any]) -> list[str]:
    anchors: list[str] = []
    for key, label in [
        ("work_mode", "工作模式"),
        ("relationship_mode", "关系模式"),
        ("self_mode", "自处模式"),
        ("global_confidence_bucket", "整体置信区间"),
    ]:
        if memory_before.get(key) == memory_after.get(key) and memory_after.get(key):
            anchors.append(f"- {label}保持不变：{memory_after[key]}。")
    if memory_before.get("identity_summary") == memory_after.get("identity_summary"):
        anchors.append("- 核心身份摘要没有结构性改写，本轮更像增量修正而不是重做人格。")
    return anchors


def build_markdown(
    existing_child_skill: Path,
    patch_path: Path,
    memory_after_path: Path,
    kernel_after_path: Path,
    out_path: Path,
) -> None:
    memory_before = load_json(existing_child_skill / "references/memory-snapshot.json")
    kernel_before = load_json(existing_child_skill / "references/agent-kernel.json")
    report_before = (existing_child_skill / "references/mirror-report.zh-CN.md").read_text(encoding="utf-8")

    patch = load_json(patch_path)
    memory_after = load_json(memory_after_path)
    kernel_after = load_json(kernel_after_path)
    report_after = Path(out_path.parent / "mirror-report.zh-CN.md").read_text(encoding="utf-8") if (out_path.parent / "mirror-report.zh-CN.md").exists() else ""

    new_material = patch.get("new_material", [])
    build_meta = patch.get("build_meta", {})
    answered_count = int(build_meta.get("answered_calibration_count", 0))

    uncertain_added = append_diff(memory_before.get("uncertain_areas", []), memory_after.get("uncertain_areas", []))
    priority_added = append_diff(memory_before.get("priority_rules", []), memory_after.get("priority_rules", []))
    risk_added = append_diff(memory_before.get("risk_rules", []), memory_after.get("risk_rules", []))
    decision_biases_added = append_diff(kernel_before.get("decision_biases", []), kernel_after.get("decision_biases", []))
    interaction_changed = summarize_changed_fields(
        memory_before.get("interaction_defaults", {}),
        memory_after.get("interaction_defaults", {}),
    )
    identity_changed = memory_before.get("identity_summary") != memory_after.get("identity_summary")
    report_changed = report_before != report_after if report_after else bool(patch.get("report_append_zh"))

    lines: List[str] = []
    lines.append("# 本轮 Refresh Changelog")
    lines.append("")
    lines.append("## 0. 刷新摘要")
    lines.append(f"- 本轮刷新结论：{patch.get('summary_zh', '已完成一次 refresh 更新。')}")
    lines.append(f"- 新增材料数量：{len(new_material)}。")
    lines.append(f"- 已回答短校准题：{answered_count} 题。")
    if identity_changed:
        lines.append("- 核心镜像摘要已补充新证据，说明这次不只是打包更新。")
    else:
        lines.append("- 核心镜像摘要未做结构性重写，这次更偏增量修正。")
    lines.append("")

    lines.append("## 1. 这次为什么触发刷新")
    if new_material:
        for item in new_material[:5]:
            title = item.get("title") or item.get("summary") or "未命名材料"
            lines.append(f"- {item.get('type', 'material')}：{title}")
    else:
        lines.append("- 本轮没有记录到新增材料，更多是规则或校准层修补。")
    if answered_count:
        lines.append(f"- 这次还吸收了 {answered_count} 道短校准题回答，用来确认变化是短期波动还是稳定趋势。")
    lines.append("")

    lines.append("## 2. 这次明确发生了什么变化")
    has_changes = False
    if identity_changed:
        has_changes = True
        lines.append("- 核心身份摘要追加了新材料结论，说明系统已把本轮变化写入长期镜像。")
    if interaction_changed:
        has_changes = True
        lines.extend(interaction_changed)
    if decision_biases_added:
        has_changes = True
        lines.append("- 新增 decision biases：")
        lines.extend(f"  - {item}" for item in decision_biases_added)
    if priority_added:
        has_changes = True
        lines.append("- 新增 priority rules：")
        lines.extend(f"  - {item}" for item in priority_added)
    if risk_added:
        has_changes = True
        lines.append("- 新增 risk rules：")
        lines.extend(f"  - {item}" for item in risk_added)
    if uncertain_added:
        has_changes = True
        lines.append("- 新增待继续观察区：")
        lines.extend(f"  - {item}" for item in uncertain_added)
    if report_changed:
        has_changes = True
        lines.append("- 镜像报告已写入“本轮刷新补记”，方便后续回看变化来源。")
    if not has_changes:
        lines.append("- 没有检测到需要单独强调的结构变化，这次 refresh 更像信息归档与轻校准。")
    lines.append("")

    lines.append("## 3. 这次没有变的锚点")
    anchors = stable_anchor_lines(memory_before, memory_after)
    if anchors:
        lines.extend(anchors[:4])
    else:
        lines.append("- 当前没有足够多的稳定锚点可展示，说明这次刷新触及面较广，建议继续观察后续版本。")
    lines.append("")

    lines.append("## 4. 目前仍然不稳的地方")
    uncertain_after = memory_after.get("uncertain_areas", [])
    if uncertain_after:
        for item in uncertain_after[:6]:
            suffix = "（本轮新增）" if item in uncertain_added else ""
            lines.append(f"- {item}{suffix}")
    else:
        lines.append("- 当前没有额外标出的不确定区，但仍建议用真实场景继续校准。")
    lines.append("")

    lines.append("## 5. 新版本现在该怎么用")
    if priority_added:
        lines.append("- 如果你接下来继续使用 child skill，优先让它沿这次新增的 priority rule 工作，而不是忽略本轮更新。")
    else:
        lines.append("- 如果你接下来继续使用 child skill，可以直接沿当前主模式工作，不需要立刻重做构建。")
    if uncertain_added:
        lines.append("- 对本轮新增的不确定区，优先补真实案例，而不是只补抽象评价。")
    if risk_added:
        lines.append("- 本轮新增了风险提醒规则，说明系统判断这里已经接近“需要防失真”的区域。")
    lines.append("- 如果之后两轮 refresh 都在改同一类问题，就不该只 refresh，应该考虑回到母 skill 做正式重校准。")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--existing-child-skill", required=True)
    parser.add_argument("--patch-json", required=True)
    parser.add_argument("--memory-after", required=True)
    parser.add_argument("--kernel-after", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    build_markdown(
        existing_child_skill=Path(args.existing_child_skill),
        patch_path=Path(args.patch_json),
        memory_after_path=Path(args.memory_after),
        kernel_after_path=Path(args.kernel_after),
        out_path=Path(args.out),
    )


if __name__ == "__main__":
    main()
