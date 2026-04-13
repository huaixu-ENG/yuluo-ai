#!/usr/bin/env python3
"""Generate a user-facing Chinese history view across multiple refresh rounds."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parse_iso_label(value: str | None) -> str:
    if not value:
        return "未知时间"
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def brief_materials(items: list[dict[str, Any]], limit: int = 3) -> list[str]:
    out: list[str] = []
    for item in items[:limit]:
        label = str(item.get("type") or "material")
        title = str(item.get("title") or item.get("summary") or item.get("note") or "未命名材料")
        out.append(f"{label}：{title}")
    return out


def load_patch_meta(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    patch_path = Path(path)
    if not patch_path.exists():
        return {}
    try:
        patch = load_json(patch_path)
    except Exception:
        return {}

    build_meta = patch.get("build_meta", {})
    return {
        "uncertain_count": len(patch.get("uncertain_areas_add", [])),
        "priority_count": len(patch.get("priority_rules_add", [])),
        "risk_count": len(patch.get("risk_rules_add", [])),
        "memory_touched": bool(patch.get("memory_updates")),
        "kernel_touched": bool(patch.get("kernel_updates")),
        "report_touched": bool(str(patch.get("report_append_zh", "")).strip()),
        "answered_calibration_count": int(build_meta.get("answered_calibration_count", 0)),
        "new_material_count": int(build_meta.get("source_new_material_count", len(patch.get("new_material", [])))),
    }


def change_focus_line(meta: dict[str, Any]) -> str:
    parts: list[str] = []
    if meta.get("memory_touched"):
        parts.append("memory")
    if meta.get("kernel_touched"):
        parts.append("kernel")
    if meta.get("report_touched"):
        parts.append("report")
    if meta.get("priority_count"):
        parts.append(f"{meta['priority_count']} 条优先规则")
    if meta.get("risk_count"):
        parts.append(f"{meta['risk_count']} 条风险规则")
    if meta.get("uncertain_count"):
        parts.append(f"{meta['uncertain_count']} 个待观察区")
    return "、".join(parts) if parts else "轻量归档，没有明显结构改写"


def build_repeated_pattern_lines(entries: list[dict[str, Any]]) -> list[str]:
    if len(entries) == 1:
        return ["- 目前只有 1 轮 refresh，已经有版本感，但还不足以判断长期漂移模式。"]

    material_type_counter: Counter[str] = Counter()
    dimension_counter: Counter[str] = Counter()
    uncertain_rounds = 0
    rule_rounds = 0
    answered_rounds = 0
    trajectory_counter: Counter[str] = Counter()

    for entry in entries:
        meta = entry.get("_patch_meta", {})
        if meta.get("uncertain_count", 0):
            uncertain_rounds += 1
        if meta.get("priority_count", 0) or meta.get("risk_count", 0):
            rule_rounds += 1
        if int(meta.get("answered_calibration_count", 0)) > 0:
            answered_rounds += 1
        for item in entry.get("new_material", []):
            material_type_counter[str(item.get("type") or "material")] += 1
        for label in entry.get("changed_dimensions", []):
            dimension_counter[str(label)] += 1
        for label in entry.get("trajectory_labels", []):
            trajectory_counter[str(label)] += 1

    lines: list[str] = []
    if uncertain_rounds >= 2:
        lines.append("- 最近多轮 refresh 都在补不确定区，说明系统仍在辨认哪些变化只是短期状态，哪些已经接近稳定结构。")
    if rule_rounds >= 2:
        lines.append("- 最近多轮都在修改 priority / risk 规则，说明当前变化更集中在“怎么推进”和“怎么防偏航”，而不是纯表层表达。")
    if answered_rounds >= 2:
        lines.append("- 多轮都依赖短校准题才能落锤，说明这些变化不能只靠材料摘要判断，仍需要用户亲自确认。")
    if material_type_counter:
        common = "、".join(f"{name} x{count}" for name, count in material_type_counter.most_common(3))
        lines.append(f"- 最近几轮最常进入 refresh 的材料类型是：{common}。")
    if dimension_counter:
        common_dims = "、".join(f"{name} x{count}" for name, count in dimension_counter.most_common(3))
        lines.append(f"- 最近几轮最常被触发的变化维度是：{common_dims}。")
    if trajectory_counter:
        common_traj = "、".join(f"{name} x{count}" for name, count in trajectory_counter.most_common(3))
        lines.append(f"- 最近几轮最常出现的趋势判断是：{common_traj}。")
    if not lines:
        lines.append("- 目前还没有足够明显的重复模式，这些 refresh 更像独立的小修正。")
    return lines


def build_state_judgment(entries: list[dict[str, Any]]) -> list[str]:
    latest = entries[-1]
    latest_meta = latest.get("_patch_meta", {})
    latest_trajectory_labels = list(dict.fromkeys(str(x) for x in latest.get("trajectory_labels", []) if str(x).strip()))

    lines: list[str] = []
    if "建议回母 skill" in latest_trajectory_labels:
        lines.append("- 当前已经出现“建议回母 skill”的维度，说明至少有一部分变化不再适合只靠 refresh 继续拖着修。")
    elif "更像连续收敛" in latest_trajectory_labels:
        lines.append("- 当前更像“局部结构正在连续收敛”，说明至少有一个维度已经不是一次性波动，而是在跨轮修正。")
    elif "更像短期波动" in latest_trajectory_labels:
        lines.append("- 当前更像“局部波动仍多于稳定结构变化”，下一轮最需要补真实案例而不是抽象评价。")
    elif latest_meta.get("uncertain_count", 0) >= 2:
        lines.append("- 当前更像“已经出现明显变化，但系统还不敢完全定性”，下一轮最需要补真实案例而不是抽象评价。")
    else:
        lines.append("- 当前更像“增量修正中的稳定收敛”，可以继续按 refresh 路线迭代，不必立刻回到母 skill 重跑。")

    if latest_meta.get("answered_calibration_count", 0):
        lines.append("- 最新一轮仍然借助了短校准题，说明用户自述确认仍然是这个阶段的重要校准来源。")
    else:
        lines.append("- 最新一轮没有明显依赖短校准题，说明这次变化更接近材料层面的直接吸收。")
    return lines


def build_markdown(source_ledger_path: Path, out_path: Path) -> None:
    source = load_json(source_ledger_path)
    history = source.get("refresh_history", [])

    lines: list[str] = []
    lines.append("# Refresh History")
    lines.append("")

    if not history:
        lines.append("## 0. 当前状态")
        lines.append("- 目前还没有 refresh 记录。第一次 refresh 后，这里会开始形成连续历史视图。")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    enriched: list[dict[str, Any]] = []
    for idx, item in enumerate(history, start=1):
        entry = dict(item)
        entry.setdefault("round", idx)
        entry.setdefault("applied_at", "")
        entry.setdefault("new_material_count", len(entry.get("new_material", [])))
        entry.setdefault("answered_calibration_count", 0)
        entry["_patch_meta"] = load_patch_meta(entry.get("patch_file"))
        if not entry.get("answered_calibration_count"):
            entry["answered_calibration_count"] = int(entry["_patch_meta"].get("answered_calibration_count", 0))
        if not entry.get("new_material_count"):
            entry["new_material_count"] = int(entry["_patch_meta"].get("new_material_count", len(entry.get("new_material", []))))
        enriched.append(entry)

    latest = enriched[-1]
    lines.append("## 0. 历史摘要")
    lines.append(f"- 累计 refresh 轮次：{len(enriched)} 轮。")
    lines.append(f"- 最新一轮：Round {latest['round']}，时间 {parse_iso_label(str(latest.get('applied_at') or ''))}。")
    lines.append(f"- 最新摘要：{latest.get('summary') or '已完成一次 refresh。'}")
    lines.append("")

    lines.append("## 1. 时间线")
    for entry in enriched:
        meta = entry.get("_patch_meta", {})
        lines.append(f"### Round {entry['round']}")
        lines.append(f"- 时间：{parse_iso_label(str(entry.get('applied_at') or ''))}")
        lines.append(f"- 触发摘要：{entry.get('summary') or '已完成一次 refresh。'}")
        lines.append(
            f"- 本轮输入：{int(entry.get('new_material_count', 0))} 份新增材料，"
            f"{int(entry.get('answered_calibration_count', 0))} 道短校准题回答。"
        )
        materials = brief_materials(entry.get("new_material", []))
        if materials:
            lines.append("- 代表材料：")
            lines.extend(f"  - {item}" for item in materials)
        if entry.get("changed_dimensions"):
            lines.append("- 本轮变化维度：" + "、".join(entry["changed_dimensions"]) + "。")
        if entry.get("trajectory_labels"):
            deduped = list(dict.fromkeys(str(x) for x in entry["trajectory_labels"] if str(x).strip()))
            lines.append("- 本轮趋势判断：" + "、".join(deduped) + "。")
        lines.append(f"- 这轮更像在改：{change_focus_line(meta)}。")
        if meta.get("uncertain_count", 0):
            lines.append("- 当前判断：这轮仍然带着明显试探性，说明系统还在分辨这是短期波动还是稳定结构。")
        elif meta.get("priority_count", 0) or meta.get("risk_count", 0):
            lines.append("- 当前判断：这轮已经在改行为规则层，说明变化开始影响实际推进方式。")
        else:
            lines.append("- 当前判断：这轮更偏材料吸收和表述补强，没有明显触及核心规则层。")
        lines.append("")

    lines.append("## 2. 最近重复出现的变化重心")
    lines.extend(build_repeated_pattern_lines(enriched))
    lines.append("")

    lines.append("## 3. 现在该把它当成什么状态")
    lines.extend(build_state_judgment(enriched))
    lines.append("")

    lines.append("## 4. 下一轮最值得补什么")
    latest_meta = latest.get("_patch_meta", {})
    if latest_meta.get("uncertain_count", 0):
        lines.append("- 优先补真实案例：最近一次具体发生在什么时候、你当时怎么选、结果怎样。")
    elif latest_meta.get("priority_count", 0) or latest_meta.get("risk_count", 0):
        lines.append("- 优先补执行后果：新规则用了之后，推进效率、后悔感、偏航率有没有变化。")
    else:
        lines.append("- 优先补新材料的上下文，而不是只补一句摘要，这样下一轮更容易判断结构变化。")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-ledger", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    build_markdown(Path(args.source_ledger), Path(args.out))


if __name__ == "__main__":
    main()
