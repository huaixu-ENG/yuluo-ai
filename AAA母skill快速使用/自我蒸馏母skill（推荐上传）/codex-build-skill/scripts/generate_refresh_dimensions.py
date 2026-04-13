#!/usr/bin/env python3
"""Generate structured per-dimension refresh notes in JSON and Markdown."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from common import DIMENSIONS, dimension_label_zh, load_json, resolve_dimension_key


STATUS_LABELS = {
    "suspected_shift": "疑似变化",
    "watch": "待继续观察",
    "reinforced": "被进一步强化",
    "rule_impact": "已进入规则层",
}

TRAJECTORY_LABELS = {
    "short_term_wobble": "更像短期波动",
    "converging": "更像连续收敛",
    "return_to_parent": "建议回母 skill",
}


def stable_json_dump(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_history_dimension_map(source_ledger: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    history_map: dict[str, list[dict[str, Any]]] = {}
    for item in source_ledger.get("refresh_history", []):
        if not isinstance(item, dict):
            continue
        path_value = item.get("refresh_dimensions_json")
        if not isinstance(path_value, str) or not path_value.strip():
            continue
        path = Path(path_value)
        if not path.exists():
            continue
        try:
            payload = load_json(path)
        except Exception:
            continue
        for dimension in payload.get("dimensions", []):
            if not isinstance(dimension, dict):
                continue
            key = str(dimension.get("key", "")).strip()
            if not key:
                continue
            history_map.setdefault(key, []).append(dimension)
    return history_map


def classify_trajectory(
    current_status: str,
    baseline_confidence_bucket: str | None,
    in_uncertain_area: bool,
    previous_entries: list[dict[str, Any]],
) -> tuple[str, str]:
    occurrence_count = len(previous_entries) + 1
    recent_streak = occurrence_count
    watch_like_count = sum(
        1
        for item in previous_entries
        if item.get("status") in {"watch", "suspected_shift"}
    )
    if current_status in {"watch", "suspected_shift"}:
        watch_like_count += 1
    rule_like_count = sum(
        1
        for item in previous_entries
        if item.get("status") in {"rule_impact", "reinforced"}
    )
    if current_status in {"rule_impact", "reinforced"}:
        rule_like_count += 1

    if recent_streak >= 3 or (occurrence_count >= 2 and watch_like_count >= 2 and rule_like_count >= 1):
        return (
            "return_to_parent",
            "同一维度已经连续多轮出现，而且一边进入规则层、一边仍然不够稳，继续只做 refresh 的收益开始下降。",
        )
    if occurrence_count >= 2 and (rule_like_count >= 1 or current_status in {"rule_impact", "reinforced"}):
        return (
            "converging",
            "同一维度已经跨轮重复出现，并开始进入规则层，说明这更像连续收敛中的结构修正，而不是一次性波动。",
        )
    if in_uncertain_area or baseline_confidence_bucket == "low":
        return (
            "short_term_wobble",
            "目前这条信号只在少量轮次出现，而且仍落在不确定区，更像短期波动或暂时情境效应。",
        )
    return (
        "short_term_wobble",
        "目前还没有足够多的跨轮证据来证明它已经稳定收敛，先按短期波动处理更稳妥。",
    )


def build_dimension_entries(
    patch: dict[str, Any],
    source_ledger_before: dict[str, Any],
    memory_before: dict[str, Any],
    memory_after: dict[str, Any],
    kernel_before: dict[str, Any],
    kernel_after: dict[str, Any],
) -> list[dict[str, Any]]:
    dimension_signals = patch.get("dimension_signals", [])
    uncertain_before = {str(x) for x in memory_before.get("uncertain_areas", [])}
    uncertain_after = {str(x) for x in memory_after.get("uncertain_areas", [])}
    uncertain_added = [item for item in memory_after.get("uncertain_areas", []) if item not in uncertain_before]

    priority_before = len(memory_before.get("priority_rules", []))
    priority_after = len(memory_after.get("priority_rules", []))
    risk_before = len(memory_before.get("risk_rules", []))
    risk_after = len(memory_after.get("risk_rules", []))
    decision_bias_before = len(kernel_before.get("decision_biases", []))
    decision_bias_after = len(kernel_after.get("decision_biases", []))
    history_map = load_history_dimension_map(source_ledger_before)

    entries: list[dict[str, Any]] = []
    for item in dimension_signals:
        if not isinstance(item, dict):
            continue
        key = resolve_dimension_key(str(item.get("key") or item.get("dimension") or "").strip())
        if not key:
            continue
        label = dimension_label_zh(key)
        before_dim = memory_before.get("dimensions", {}).get(key, {})
        after_dim = memory_after.get("dimensions", {}).get(key, before_dim)
        in_uncertain_after = label in uncertain_after
        new_watch_topics = [topic for topic in uncertain_added if topic != label]

        status = str(item.get("status") or "suspected_shift")
        if in_uncertain_after and status == "suspected_shift":
            status = "watch"
        elif (priority_after > priority_before or risk_after > risk_before or decision_bias_after > decision_bias_before) and status == "suspected_shift":
            status = "rule_impact"
        previous_entries = history_map.get(key, [])
        trajectory_class, trajectory_reason = classify_trajectory(
            current_status=status,
            baseline_confidence_bucket=after_dim.get("confidence_bucket"),
            in_uncertain_area=in_uncertain_after,
            previous_entries=previous_entries,
        )

        entries.append(
            {
                "key": key,
                "label_zh": label,
                "status": status,
                "status_zh": STATUS_LABELS.get(status, status),
                "reason": str(item.get("reason") or "本轮新增材料让这里出现了新的变化线索。").strip(),
                "followup": str(item.get("followup") or "继续补最近一次真实案例。").strip(),
                "baseline_score": after_dim.get("score"),
                "baseline_confidence": after_dim.get("confidence"),
                "baseline_confidence_bucket": after_dim.get("confidence_bucket"),
                "baseline_qualitative_label": after_dim.get("qualitative_label"),
                "in_uncertain_area": in_uncertain_after,
                "rule_layer_changed": (priority_after > priority_before) or (risk_after > risk_before) or (decision_bias_after > decision_bias_before),
                "new_watch_topics": new_watch_topics[:3],
                "previous_occurrences": len(previous_entries),
                "trajectory_class": trajectory_class,
                "trajectory_class_zh": TRAJECTORY_LABELS[trajectory_class],
                "trajectory_reason": trajectory_reason,
            }
        )

    return entries


def build_markdown(
    patch: dict[str, Any],
    entries: list[dict[str, Any]],
    out_md: Path,
) -> None:
    answered_count = int(patch.get("build_meta", {}).get("answered_calibration_count", 0))
    lines: list[str] = []
    lines.append("# 本轮变化维度说明")
    lines.append("")
    lines.append("## 0. 摘要")
    if entries:
        labels = "、".join(entry["label_zh"] for entry in entries)
        lines.append(f"- 本轮重点维度：{labels}。")
    else:
        lines.append("- 本轮没有明确标出核心变化维度，更多是轻量归档与校准。")
    lines.append(f"- 已回答短校准题：{answered_count} 题。")
    lines.append("- 这里写的是“本轮变化信号”，不是整个人格被彻底改写。")
    lines.append("")

    lines.append("## 1. 维度卡片")
    if not entries:
        lines.append("- 当前没有结构化维度卡片可展示。")
    for entry in entries:
        lines.append(f"### {entry['label_zh']}")
        lines.append(f"- 当前判断：{entry['status_zh']}。")
        lines.append(f"- 趋势判断：{entry['trajectory_class_zh']}。")
        if entry.get("baseline_score") is not None:
            lines.append(
                f"- 既有镜像基线：{entry['baseline_score']}/100，"
                f"置信度 {entry.get('baseline_confidence', '未知')}（{entry.get('baseline_confidence_bucket', 'unknown')}）。"
            )
        if entry.get("baseline_qualitative_label"):
            lines.append(f"- 既有镜像里的默认轮廓：{entry['baseline_qualitative_label']}。")
        lines.append(f"- 为什么这轮会提它：{entry['reason']}")
        if entry.get("rule_layer_changed"):
            lines.append("- 本轮同时触及了规则层，说明这个变化已经开始影响实际推进方式，而不只是描述层。")
        else:
            lines.append("- 本轮还没有明显写进规则层，更像先冒出信号，后续需要继续确认。")
        if entry.get("in_uncertain_area"):
            lines.append("- 当前仍在不确定区，说明系统还不愿意把它直接写成长期稳定人格结论。")
        if entry.get("previous_occurrences"):
            lines.append(f"- 历史上它已经在之前 {entry['previous_occurrences']} 轮里出现过，不是第一次冒出来。")
        lines.append(f"- 为什么给这个趋势判断：{entry['trajectory_reason']}")
        if entry.get("new_watch_topics"):
            lines.append("- 关联观察点：" + "、".join(entry["new_watch_topics"]) + "。")
        lines.append(f"- 下一步最值得补：{entry['followup']}")
        lines.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--existing-child-skill", required=True)
    parser.add_argument("--patch-json", required=True)
    parser.add_argument("--memory-after", required=True)
    parser.add_argument("--kernel-after", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    args = parser.parse_args()

    child = Path(args.existing_child_skill)
    patch = load_json(args.patch_json)
    source_ledger_before = load_json(child / "references/source-ledger.json")
    memory_before = load_json(child / "references/memory-snapshot.json")
    kernel_before = load_json(child / "references/agent-kernel.json")
    memory_after = load_json(args.memory_after)
    kernel_after = load_json(args.kernel_after)

    entries = build_dimension_entries(patch, source_ledger_before, memory_before, memory_after, kernel_before, kernel_after)
    payload = {
        "summary_zh": patch.get("summary_zh", "已完成一次 refresh 更新。"),
        "dimension_signal_count": len(entries),
        "dimensions": entries,
        "dimension_labels": [entry["label_zh"] for entry in entries],
        "trajectory_labels": [entry["trajectory_class_zh"] for entry in entries],
    }

    stable_json_dump(payload, Path(args.out_json))
    build_markdown(patch, entries, Path(args.out_md))


if __name__ == "__main__":
    main()
