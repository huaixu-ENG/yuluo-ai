#!/usr/bin/env python3
"""Generate a more practical Chinese mirror report from persona_model.json."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from common import DIMENSIONS, load_json


def confidence_label(bucket: str) -> str:
    mapping = {
        "high": "高",
        "medium": "中",
        "low": "低",
    }
    return mapping.get(bucket, bucket)


def tendency_band_label(score: float) -> str:
    if score >= 65:
        return "高倾向区"
    if score <= 35:
        return "低倾向区"
    return "中间区"


def stable_dimension_keys(persona: Dict[str, Any], limit: int = 3) -> List[str]:
    dims = persona["dimensions"]
    ranked = sorted(
        dims.items(),
        key=lambda kv: (
            1 if kv[1]["confidence_bucket"] == "high" else 0,
            1 if kv[1]["confidence_bucket"] == "medium" else 0,
            abs(float(kv[1]["score"]) - 50.0),
            float(kv[1]["confidence"]),
            int(kv[1]["evidence_count"]),
        ),
        reverse=True,
    )
    picked = [
        key for key, item in ranked
        if item["confidence_bucket"] != "low" and abs(float(item["score"]) - 50.0) >= 10
    ]
    if len(picked) < limit:
        picked = [key for key, _ in ranked]
    return picked[:limit]


def dim_descriptor(dim_key: str, score: float) -> str:
    if score >= 65:
        return DIMENSIONS[dim_key]["high"]
    if score <= 35:
        return DIMENSIONS[dim_key]["low"]
    return "居中、视情境变化"


def practical_reading(dim_key: str, score: float) -> str:
    if dim_key == "structure_need":
        return "更适合在顺序清楚、规则明确的环境里稳定发挥。" if score >= 55 else "不必等结构完全成形，也能一边做一边调整。"
    if dim_key == "ambiguity_tolerance":
        return "信息不完整时也能先试一小步。" if score >= 55 else "遇到模糊和边界不清时，状态会明显被消耗。"
    if dim_key == "long_termism":
        return "做决定时会自动把长期代价和后悔成本算进去。" if score >= 55 else "更容易被眼前反馈和即时效率牵引。"
    if dim_key == "relation_boundary":
        return "会区分角色和距离感，不太愿意把关系混成一团。" if score >= 55 else "关系更偏开放流动，愿意自然延展。"
    if dim_key == "privacy_guard":
        return "公开表达前会主动筛选和保护自己。" if score >= 55 else "对暴露个人过程和想法的警觉度较低。"
    if dim_key == "expression_directness":
        return "需要表态时更偏直给。" if score >= 55 else "更看语气和余地，倾向先缓冲再表达。"
    if dim_key == "risk_posture":
        return "在看见上行空间时愿意承担更大不确定性。" if score >= 55 else "会优先守住底线和退路。"
    if dim_key == "status_sensitivity":
        return "外部评价和比较更容易影响情绪与判断。" if score >= 55 else "外部排序感对判断牵引较弱。"
    if dim_key == "novelty_drive":
        return "容易被新鲜刺激和变化感持续吸引。" if score >= 55 else "更愿意沿熟悉路径深化，而不是频繁换轨。"
    if dim_key == "evidence_reliance":
        return "更信根据、样本和验证，而不是只凭感觉拍板。" if score >= 55 else "更允许直觉先动，再在过程里补验证。"
    if dim_key == "execution_activation":
        return "一旦认定方向，通常比较容易真的推起来。" if score >= 55 else "想得不少，但启动仍需要更强触发。"
    if dim_key == "emotional_regulation":
        return "情绪出现时仍较能把判断和行动稳住。" if score >= 55 else "情绪更容易渗进判断或执行。"
    if dim_key == "aesthetic_minimalism":
        return "更偏干净、克制、留白式的内容。" if score >= 55 else "更偏丰盛、刺激密度高的内容。"
    return "这项特征已经显现，但还需要结合更多真实场景来使用。"


def uncertain_reason(item: Dict[str, Any]) -> str:
    evidence_count = int(item["evidence_count"])
    score = float(item["score"])
    confidence = float(item["confidence"])
    if evidence_count <= 1:
        return "几乎只靠单一题目或单一材料，样本太薄。"
    if confidence < 0.55 and abs(score - 50.0) >= 12:
        return "方向已经冒出来了，但还缺跨场景证据来确认是不是稳定结构。"
    if confidence < 0.55:
        return "当前线索比较分散，更像受情境影响，先不要急着下标签。"
    return "有趋势，但还需要更多例子压实。"


def strongest_signal_sentence(persona: Dict[str, Any]) -> str:
    keys = stable_dimension_keys(persona, limit=3)
    dims = persona["dimensions"]
    parts = [f"{dims[key]['label_zh']}上更偏{dim_descriptor(key, float(dims[key]['score']))}" for key in keys]
    return "目前最稳定的轮廓是：" + "、".join(parts) + "。"


def decision_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    lines.append(f"- 这类人做判断时，通常先看：{persona['mode_summaries']['work_mode']}。")
    lines.append(
        f"- 如果信息不足，他大概率会{'先补边界和根据' if float(dims['evidence_reliance']['score']) >= 55 or float(dims['ambiguity_tolerance']['score']) <= 45 else '先凭经验推进一小步'}。"
    )
    lines.append(
        f"- 风险处理上，更像{'看清底线后再动' if float(dims['risk_posture']['score']) <= 45 else '有把握就敢压'}，而不是纯冲动或纯保守。"
    )
    return lines


def relationship_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    lines.append(f"- 关系与表达的默认模式是：{persona['mode_summaries']['relationship_mode']}。")
    lines.append(
        f"- 公开场景里，他{'会主动收口、保护边界' if float(dims['privacy_guard']['score']) >= 55 else '对暴露个人过程的警觉度没那么高'}。"
    )
    if dims["expression_directness"]["confidence_bucket"] == "low":
        lines.append("- 表达直接度目前有一点偏直给的趋势，但这项还不够稳，最好继续看真实冲突场景。")
    else:
        lines.append(
            f"- 当需要说不同意见时，他{'更可能直接点明核心' if float(dims['expression_directness']['score']) >= 55 else '更可能先给缓冲、再给结论'}。"
        )
    return lines


def authentic_self_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    if float(dims["structure_need"]["score"]) >= 55:
        lines.append("- 当目标、边界、顺序都相对清楚时，他通常最稳定。")
    if float(dims["long_termism"]["score"]) >= 55:
        lines.append("- 当任务允许看长期回报，而不是只拼即时反馈时，他更像自己。")
    if float(dims["relation_boundary"]["score"]) >= 55 or float(dims["privacy_guard"]["score"]) >= 55:
        lines.append("- 当关系边界明确、无需过度暴露自己时，他更能自然发挥。")
    if not lines:
        lines.append("- 当前数据还不足以稳定描述“最像自己”的固定场景，建议后续补场景化反例。")
    return lines[:3]


def distorted_self_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    if persona["contradictions"]:
        lines.extend([f"- {item}" for item in persona["contradictions"][:2]])
    if float(dims["ambiguity_tolerance"]["score"]) <= 45:
        lines.append("- 模糊、边界不清、反复变动的环境，会显著增加内耗。")
    if float(dims["status_sensitivity"]["score"]) >= 55:
        lines.append("- 被评价、比较、体面压力持续触发时，更容易偏离自己的标尺。")
    if float(dims["emotional_regulation"]["confidence"]) < 0.55:
        lines.append("- 情绪调节目前证据还不稳，压力场景下是否会偏航，仍需要更多真实案例。")
    if not lines:
        lines.append("- 当前还没有特别尖锐的失真场景，但仍建议继续补“我什么时候最不像我”的反例。")
    return lines[:4]


def action_gap_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    if float(dims["long_termism"]["score"]) >= 55 and float(dims["execution_activation"]["score"]) >= 55:
        lines.append("- 想法和启动目前是同向的，说明他不是只有判断、没有动作的人。")
    elif float(dims["long_termism"]["score"]) >= 55 and float(dims["execution_activation"]["score"]) < 55:
        lines.append("- 想法通常比行动更成熟，真正开第一步可能还需要外部触发。")
    else:
        lines.append("- 目前看不出特别大的“想很多但完全不做”的断层，但要继续观察长期坚持度。")

    if float(dims["structure_need"]["score"]) >= 55 and float(dims["ambiguity_tolerance"]["score"]) <= 45:
        lines.append("- 计划一旦缺顺序、缺规则、缺边界，执行质量就容易掉下来。")
    if float(dims["risk_posture"]["score"]) <= 45:
        lines.append("- 真正拉开行动差距的，往往不是懒，而是他先要确认风险是不是值得。")
    return lines[:3]


def preference_lines(persona: Dict[str, Any]) -> List[str]:
    dims = persona["dimensions"]
    lines = []
    lines.append(
        f"- 内容偏好上，他更可能被{'克制、留白、结构清楚' if float(dims['aesthetic_minimalism']['score']) >= 55 else '丰盛、热闹、刺激密度更高'}的内容吸引。"
    )
    lines.append(
        f"- 路径选择上，他更偏{'熟悉路径深化' if float(dims['novelty_drive']['score']) <= 45 else '探索新鲜体验'}。"
    )
    lines.append(
        f"- 如果一个内容同时满足“{'有根据' if float(dims['evidence_reliance']['score']) >= 55 else '有感觉'}”和“{'有长期价值' if float(dims['long_termism']['score']) >= 55 else '有即时反馈'}”，它更容易留住他。"
    )
    return lines


def uncertain_lines(persona: Dict[str, Any]) -> List[str]:
    ranked = sorted(
        persona["dimensions"].items(),
        key=lambda kv: (float(kv[1]["confidence"]), int(kv[1]["evidence_count"]), abs(float(kv[1]["score"]) - 50.0)),
    )
    lines = []
    for _, item in ranked:
        if item["confidence_bucket"] == "low":
            lines.append(
                f"- {item['label_zh']}：{uncertain_reason(item)}（当前按“{tendency_band_label(float(item['score']))}”理解，线索 {item['evidence_count']} 条）"
            )
        if len(lines) >= 4:
            break
    if not lines:
        lines.append("- 当前主要维度都已有基础覆盖，后续重点改为补反例和边界条件。")
    return lines


def agent_lines(persona: Dict[str, Any]) -> List[str]:
    return [
        "- 这份报告适合用来做 mirror-chat、decision-review、creative-copilot，不适合替本人拍板高风险决定。",
        "- 遇到法律、医疗、财务、关系破裂、不可逆选择时，仍应升级给本人确认。",
        f"- 当前蒸馏进度建议对外展示为：{persona['notes']['recommended_external_progress']}。",
    ]


def interpretation_lines(persona: Dict[str, Any]) -> List[str]:
    return [
        "- 这是一份数字认知镜像的工作模型，不是人格绝对真相，也不是临床诊断。",
        f"- 当前整体可信度只按等级读取：{confidence_label(persona['global_confidence_bucket'])}。",
        "- 维度结果优先按“高倾向区 / 中间区 / 低倾向区”理解，不把小数分当作精密测量结果。",
        "- 如果后续新增材料连续与当前结论相反，应优先重估，而不是维护旧结论。",
    ]


def counter_evidence_lines(persona: Dict[str, Any]) -> List[str]:
    lines = [
        "- 两个以上真实场景持续与当前结论相反。",
        "- 新材料进入后，短校准题回答稳定偏向另一侧。",
        "- refresh history 连续两轮都提示某一维度在收敛到新方向。",
    ]
    if persona["uncertain_areas"]:
        lines.append(f"- 当前这几个不确定区最容易先被推翻或修正：{'、'.join(persona['uncertain_areas'][:4])}。")
    return lines


def detail_line(item: Dict[str, Any]) -> str:
    return (
        f"- {item['label_zh']}：{tendency_band_label(float(item['score']))}，"
        f"当前描述词“{item['qualitative_label']}”，稳定度 {confidence_label(item['confidence_bucket'])}，"
        f"线索 {item['evidence_count']} 条。"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persona", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    persona = load_json(args.persona)
    dims = persona["dimensions"]
    stable_keys = stable_dimension_keys(persona, limit=3)
    stable_labels = "、".join(dims[key]["label_zh"] for key in stable_keys)

    lines: List[str] = []
    lines.append("# 数字认知镜像报告")
    lines.append("")
    lines.append("## 0. 一屏摘要")
    lines.append(persona["identity_summary"])
    lines.append(f"当前最稳的三条线索是：{stable_labels}。")
    lines.append(strongest_signal_sentence(persona))
    lines.append(
        f"当前整体可信度：{confidence_label(persona['global_confidence_bucket'])}，"
        f"基于 {persona['notes']['question_count']} 题回答与 {persona['notes']['evidence_items']} 条补充材料。"
    )
    lines.append("")

    lines.append("## 1. 这份结果该怎么读")
    lines.extend(interpretation_lines(persona))
    lines.append("")

    lines.append("## 2. 这个人通常怎么做判断")
    lines.extend(decision_lines(persona))
    lines.append("")

    lines.append("## 3. 这个人在人际和表达上怎么运行")
    lines.extend(relationship_lines(persona))
    lines.append("")

    lines.append("## 4. 这个人什么时候最像自己")
    lines.extend(authentic_self_lines(persona))
    lines.append("")

    lines.append("## 5. 这个人什么时候最不像自己")
    lines.extend(distorted_self_lines(persona))
    lines.append("")

    lines.append("## 6. 行动与计划偏差")
    lines.extend(action_gap_lines(persona))
    lines.append("")

    lines.append("## 7. 审美与内容偏好")
    lines.extend(preference_lines(persona))
    lines.append("")

    lines.append("## 8. 目前还不稳的地方")
    lines.extend(uncertain_lines(persona))
    lines.append("")

    lines.append("## 9. 什么证据会推翻当前结论")
    lines.extend(counter_evidence_lines(persona))
    lines.append("")

    lines.append("## 10. 给本人和代理怎么用")
    lines.extend(agent_lines(persona))
    lines.append("")

    lines.append("## 11. 维度明细（按区间与稳定度读取）")
    for key in DIMENSIONS:
        lines.append(detail_line(dims[key]))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
