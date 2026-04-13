#!/usr/bin/env python3
"""Common helpers for the self-distillation skill."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

DIMENSIONS: Dict[str, Dict[str, str]] = {
    "structure_need": {
        "zh": "结构需求",
        "high": "偏结构化、偏秩序",
        "low": "偏流动、偏即兴",
    },
    "ambiguity_tolerance": {
        "zh": "不确定耐受",
        "high": "能容忍模糊与试错",
        "low": "遇到模糊会明显不适",
    },
    "long_termism": {
        "zh": "长期主义",
        "high": "更看长期代价与后悔",
        "low": "更看当下反馈与即时性",
    },
    "relation_boundary": {
        "zh": "关系边界",
        "high": "边界清晰、角色分层明显",
        "low": "边界开放、容易混合角色",
    },
    "privacy_guard": {
        "zh": "隐私防御",
        "high": "公开表达谨慎、重保护",
        "low": "公开暴露容忍度更高",
    },
    "expression_directness": {
        "zh": "表达直接度",
        "high": "表达更直、少绕弯",
        "low": "表达更含蓄、更多缓冲",
    },
    "risk_posture": {
        "zh": "风险姿态",
        "high": "更敢尝试、容忍风险",
        "low": "更保守、先求稳",
    },
    "status_sensitivity": {
        "zh": "地位敏感",
        "high": "容易受比较、体面、评价触发",
        "low": "较少被外部排序牵引",
    },
    "novelty_drive": {
        "zh": "新奇驱动",
        "high": "偏探索、偏新鲜刺激",
        "low": "偏稳定、偏熟悉路径",
    },
    "evidence_reliance": {
        "zh": "证据依赖",
        "high": "重验证、重根据",
        "low": "更允许直觉先行",
    },
    "execution_activation": {
        "zh": "行动启动",
        "high": "容易启动、容易推进",
        "low": "启动慢、需要更强触发",
    },
    "emotional_regulation": {
        "zh": "情绪调节",
        "high": "能较稳地消化情绪",
        "low": "情绪更易污染判断或行动",
    },
    "aesthetic_minimalism": {
        "zh": "审美克制",
        "high": "偏干净、偏克制、偏留白",
        "low": "偏丰盛、偏热闹、偏刺激",
    },
}

DIMENSION_LABEL_TO_KEY: Dict[str, str] = {
    meta["zh"]: key
    for key, meta in DIMENSIONS.items()
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump_json(data: Any, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve_dimension_key(value: str | None) -> str | None:
    if not value:
        return None
    if value in DIMENSIONS:
        return value
    return DIMENSION_LABEL_TO_KEY.get(value)


def dimension_label_zh(value: str | None) -> str:
    key = resolve_dimension_key(value)
    if key:
        return DIMENSIONS[key]["zh"]
    return str(value or "")


def map_scale_5(value: int | float) -> float:
    mapping = {1: -2.0, 2: -1.0, 3: 0.0, 4: 1.0, 5: 2.0}
    try:
        ivalue = int(value)
    except Exception as exc:  # pragma: no cover - defensive
        raise ValueError(f"invalid scale_5 value: {value}") from exc
    if ivalue not in mapping:
        raise ValueError(f"scale_5 value must be 1-5, got {value}")
    return mapping[ivalue]


def score_to_percent(mean_score: float) -> float:
    return clamp(50.0 + mean_score * 25.0, 0.0, 100.0)


def confidence_bucket(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.55:
        return "medium"
    return "low"


def top_items(mapping: Dict[str, float], limit: int = 5) -> list[tuple[str, float]]:
    return sorted(mapping.items(), key=lambda kv: kv[1], reverse=True)[:limit]
