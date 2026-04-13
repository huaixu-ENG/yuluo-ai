#!/usr/bin/env python3
"""Build a structured refresh patch from new material summaries and answered calibration.

This keeps refresh-avatar practical: users or surrounding workflows can feed a compact JSON
summary of new material plus optional answered calibration, and get a deterministic patch packet
for refresh_avatar_bundle.py.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any
import json

from common import dimension_label_zh, dump_json, load_json, resolve_dimension_key
from validate_distillation_inputs import validate_answered_calibration, validate_new_material


def read_text_if_exists(path: str | None) -> str:
    if not path:
        return ""
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"Input text file not found: {p}")
    return p.read_text(encoding="utf-8").strip()


def append_unique(seq: list[str], items: list[str]) -> list[str]:
    seen = set(seq)
    out = list(seq)
    for item in items:
        if item and item not in seen:
            out.append(item)
            seen.add(item)
    return out


def build_summary(new_material: list[dict[str, Any]], drift_points: list[str], operator_note: str) -> str:
    parts: list[str] = []
    if new_material:
        brief = []
        for item in new_material[:5]:
            label = item.get("type", "material")
            title = item.get("title") or item.get("summary") or "未命名材料"
            brief.append(f"{label}:{title}")
        parts.append("本轮新增材料：" + "；".join(brief))
    if drift_points:
        parts.append("疑似变化维度：" + "、".join(drift_points))
    if operator_note:
        parts.append(operator_note)
    return "。".join([p for p in parts if p]).strip() or "新增材料已吸收，进入刷新补丁流程。"


def build_report_append(summary_zh: str, evidence_takeaways: list[str], answered_calibration: list[dict[str, Any]]) -> str:
    lines = [summary_zh]
    if evidence_takeaways:
        lines.append("本轮材料要点：")
        lines.extend(f"- {x}" for x in evidence_takeaways)
    if answered_calibration:
        lines.append("本轮短校准题回答摘录：")
        for item in answered_calibration[:5]:
            q = item.get("question") or item.get("prompt_cn") or "问题"
            a = item.get("answer") or item.get("answer_cn") or "未提供"
            lines.append(f"- {q}：{a}")
    return "\n".join(lines).strip()


def normalize_dimension_signals(
    raw_signals: Any,
    drift_points: list[str],
    evidence_takeaways: list[str],
    micro_policy: str,
) -> list[dict[str, str]]:
    signals: list[dict[str, str]] = []

    if isinstance(raw_signals, list):
        for item in raw_signals:
            if not isinstance(item, dict):
                continue
            dimension_raw = str(item.get("dimension", "")).strip()
            key = resolve_dimension_key(dimension_raw)
            if not key:
                continue
            label = dimension_label_zh(key)
            reason = str(item.get("reason") or "本轮新增材料与回答让这里出现了新的变化信号。").strip()
            followup = str(item.get("followup") or micro_policy or "继续补最近一次真实案例。").strip()
            status = str(item.get("status") or "suspected_shift").strip()
            signals.append(
                {
                    "key": key,
                    "label_zh": label,
                    "status": status,
                    "reason": reason,
                    "followup": followup,
                }
            )

    if signals:
        return signals

    default_reason = "；".join(evidence_takeaways[:2]).strip() or "本轮新增材料显示这里出现了新的变化线索。"
    default_followup = micro_policy or "优先补最近一次真实案例，而不是只补抽象评价。"
    for item in drift_points:
        key = resolve_dimension_key(item)
        if not key:
            continue
        signals.append(
            {
                "key": key,
                "label_zh": dimension_label_zh(key),
                "status": "suspected_shift",
                "reason": default_reason,
                "followup": default_followup,
            }
        )
    return signals


def apply_answer_hints(memory_updates: dict[str, Any], kernel_updates: dict[str, Any], answered_calibration: list[dict[str, Any]]) -> tuple[list[str], list[str], list[str]]:
    uncertain_add: list[str] = []
    priority_add: list[str] = []
    risk_add: list[str] = []

    for item in answered_calibration:
        hints = item.get("hints") or {}
        for key, value in hints.items():
            if key == "uncertain_areas_add" and isinstance(value, list):
                uncertain_add = append_unique(uncertain_add, [str(x) for x in value])
            elif key == "priority_rules_add" and isinstance(value, list):
                priority_add = append_unique(priority_add, [str(x) for x in value])
            elif key == "risk_rules_add" and isinstance(value, list):
                risk_add = append_unique(risk_add, [str(x) for x in value])
            elif key == "memory_updates" and isinstance(value, dict):
                memory_updates.update(value)
            elif key == "kernel_updates" and isinstance(value, dict):
                kernel_updates.update(value)
    return uncertain_add, priority_add, risk_add


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--child-skill", required=True, help="Existing exported child skill directory")
    parser.add_argument("--new-material-json", required=True, help="JSON file describing new materials and drift observations")
    parser.add_argument("--answered-calibration-json", help="Optional answered short calibration JSON")
    parser.add_argument("--operator-note-file", help="Optional plain-text operator note to append")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    child = Path(args.child_skill)
    if not child.exists():
        raise SystemExit(f"Child skill directory not found: {child}")

    new_material_payload = load_json(args.new_material_json)
    answered_payload = load_json(args.answered_calibration_json) if args.answered_calibration_json else {"answers": []}
    operator_note = read_text_if_exists(args.operator_note_file)

    errors: list[str] = []
    validate_new_material(new_material_payload, errors)
    validate_answered_calibration(answered_payload, errors)
    if errors:
        raise SystemExit("Refresh patch input validation failed:\n- " + "\n- ".join(errors))

    memory = load_json(child / "references/memory-snapshot.json")
    kernel = load_json(child / "references/agent-kernel.json")

    new_material = new_material_payload.get("new_material", [])
    drift_points = [str(x) for x in new_material_payload.get("drift_points", [])]
    evidence_takeaways = [str(x) for x in new_material_payload.get("evidence_takeaways", [])]
    memory_updates = dict(new_material_payload.get("memory_updates", {}))
    kernel_updates = dict(new_material_payload.get("kernel_updates", {}))
    micro_questions = new_material_payload.get("micro_questions")
    micro_policy = new_material_payload.get("micro_policy")
    identity_append = str(new_material_payload.get("identity_summary_append", "")).strip()
    dimension_signals = normalize_dimension_signals(
        new_material_payload.get("dimension_signals"),
        drift_points,
        evidence_takeaways,
        str(micro_policy or "").strip(),
    )

    answered_calibration = answered_payload.get("answers", []) if isinstance(answered_payload, dict) else []
    uncertain_add, priority_add, risk_add = apply_answer_hints(memory_updates, kernel_updates, answered_calibration)

    summary_zh = str(new_material_payload.get("summary_zh") or build_summary(new_material, drift_points, operator_note)).strip()
    report_append_zh = str(new_material_payload.get("report_append_zh") or build_report_append(summary_zh, evidence_takeaways, answered_calibration)).strip()

    # Gentle defaults based on current state when explicit values were not provided.
    if drift_points:
        uncertain_add = append_unique(uncertain_add, drift_points)
    if not identity_append and evidence_takeaways:
        identity_append = "本轮新增材料显示：" + "；".join(evidence_takeaways[:3])

    patch = {
        "summary_zh": summary_zh,
        "new_material": new_material,
        "memory_updates": memory_updates,
        "kernel_updates": kernel_updates,
        "uncertain_areas_add": uncertain_add,
        "priority_rules_add": priority_add,
        "risk_rules_add": risk_add,
        "identity_summary_append": identity_append,
        "report_append_zh": report_append_zh,
        "dimension_signals": dimension_signals,
    }
    if micro_questions:
        patch["micro_questions"] = micro_questions
    if micro_policy:
        patch["micro_policy"] = micro_policy

    # Include a tiny manifest that helps humans understand what this patch is based on.
    patch["build_meta"] = {
        "existing_identity_summary": memory.get("identity_summary", ""),
        "kernel_identity_summary": kernel.get("identity_summary", ""),
        "source_new_material_count": len(new_material),
        "answered_calibration_count": len(answered_calibration),
        "dimension_signal_count": len(dimension_signals),
    }

    dump_json(patch, args.out)
    print(f"[OK] wrote {args.out}")


if __name__ == "__main__":
    main()
