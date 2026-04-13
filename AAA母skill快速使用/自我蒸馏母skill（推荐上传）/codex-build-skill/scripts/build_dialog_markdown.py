#!/usr/bin/env python3
"""Build single-file dialog-upload markdown variants for public releases."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from common import load_json


TIER_META = {
    "low": {"label": "见己 36 / low", "batch_count": 2, "target_count": 36},
    "mid": {"label": "百镜 108 / mid", "batch_count": 4, "target_count": 108},
    "high": {"label": "九渊 333 / high", "batch_count": 9, "target_count": 333},
}

FIXED_FRONT_LIMITS = {
    "low": 1,
    "mid": 2,
    "high": 3,
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def strip_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        return text.strip()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return text.strip()
    return parts[2].strip()


def load_markdown(path: Path) -> str:
    return strip_frontmatter(path.read_text(encoding="utf-8"))


def extract_h2_section(markdown: str, heading: str) -> str:
    pattern = rf"^## {re.escape(heading)}\n"
    match = re.search(pattern, markdown, flags=re.MULTILINE)
    if not match:
        raise ValueError(f"missing h2 section: {heading}")
    start = match.end()
    next_match = re.search(r"^## ", markdown[start:], flags=re.MULTILINE)
    end = start + next_match.start() if next_match else len(markdown)
    return markdown[start:end].strip()


def render_question(question: dict[str, Any], index: int) -> list[str]:
    lines = [
        f"{index}. `{question['id']}` [{question['type']}] {question['prompt_cn']}",
    ]
    qtype = question.get("type")
    if qtype == "tradeoff_ab":
        options = question.get("options", {})
        lines.append("   - 作答：直接回复 `A` 或 `B`。")
        lines.append(f"   - A：{options.get('A', '')}")
        lines.append(f"   - B：{options.get('B', '')}")
    elif qtype == "scale_5":
        lines.append(f"   - 作答：{question.get('response_hint_cn', '1=完全不像我，5=非常像我')}")
    else:
        hint = question.get("response_hint_cn")
        if hint:
            lines.append(f"   - 作答提示：{hint}")
    return lines


def stage_label(question: dict[str, Any]) -> str:
    return f"{question.get('stage_name_cn', question.get('stage_key', '未分组'))} / {question.get('stage_key', '')}"


def render_fixed_front_appendix(question_bank: list[dict[str, Any]], tier: str) -> str:
    tier_key = f"{tier}_batch"
    fixed_limit = FIXED_FRONT_LIMITS[tier]
    relevant = [q for q in question_bank if q.get(tier_key) is not None and int(q.get(tier_key, 0)) <= fixed_limit]
    relevant.sort(key=lambda item: (int(item.get(tier_key, 0)), int(item.get("stage_index", 0)), item["id"]))
    by_batch: dict[int, list[dict[str, Any]]] = {}
    for question in relevant:
        batch = int(question[tier_key])
        by_batch.setdefault(batch, []).append(question)

    lines = [
        f"## {TIER_META[tier]['label']} 固定前段",
        f"- 这部分是固定基线，共 {len(relevant)} 题，{len(by_batch)} 批。",
        f"- 正式运行时，先完成这些固定批次，再进入后段自适应选题。",
        "",
    ]
    for batch in sorted(by_batch):
        batch_questions = by_batch[batch]
        lines.append(f"### Batch {batch}")
        current_stage = None
        index = 1
        for question in batch_questions:
            stage = stage_label(question)
            if stage != current_stage:
                if current_stage is not None:
                    lines.append("")
                lines.append(f"#### {stage}")
                current_stage = stage
            lines.extend(render_question(question, index))
            index += 1
        lines.append("")
    return "\n".join(lines).rstrip()


def adaptive_candidate_pool(question_bank: list[dict[str, Any]], tier: str) -> list[dict[str, Any]]:
    fixed_limit = FIXED_FRONT_LIMITS[tier]
    pool: dict[str, dict[str, Any]] = {}

    def add_candidates(batch_key: str, min_batch: int) -> None:
        for question in question_bank:
            batch_value = question.get(batch_key)
            if batch_value is None or int(batch_value) < min_batch:
                continue
            pool.setdefault(question["id"], question)

    add_candidates(f"{tier}_batch", fixed_limit + 1)
    if tier == "low":
        add_candidates("mid_batch", 2)
        add_candidates("high_batch", 2)
    elif tier == "mid":
        add_candidates("high_batch", 3)

    return sorted(pool.values(), key=lambda item: (int(item.get("stage_index", 0)), item["id"]))


def render_adaptive_candidate_appendix(question_bank: list[dict[str, Any]], tier: str) -> str:
    relevant = adaptive_candidate_pool(question_bank, tier)
    by_stage: dict[str, list[dict[str, Any]]] = {}
    for question in relevant:
        by_stage.setdefault(stage_label(question), []).append(question)

    lines = [
        f"## {TIER_META[tier]['label']} 自适应后段候选题池",
        f"- 这不是固定顺序题单，而是后段动态选题池，共 {len(relevant)} 题。",
        "- 真实运行时，模型应根据前段回答、矛盾点、材料证据缺口和当前不稳维度，从下面动态挑选。",
        "- 不要求把下面所有题都按原顺序照表全问。",
        "",
    ]
    for stage in sorted(by_stage):
        lines.append(f"### {stage}")
        for index, question in enumerate(by_stage[stage], start=1):
            lines.extend(render_question(question, index))
        lines.append("")
    return "\n".join(lines).rstrip()


def render_preview_questions(question_bank: list[dict[str, Any]], preview_spec: dict[str, Any]) -> str:
    lookup = {question["id"]: question for question in question_bank}
    lines = [
        "# Quick Mirror / 15 分钟预览题",
        f"- 预计时长：{preview_spec.get('duration_minutes', 15)} 分钟",
        "",
    ]
    for index, question_id in enumerate(preview_spec.get("question_ids", []), start=1):
        question = lookup[question_id]
        lines.extend(render_question(question, index))
        lines.append("")
    material = preview_spec.get("material_request", {})
    lines.extend(
        [
            "## 预览材料",
            "- 默认是否主动索要：否",
            f"- 如果你主动愿意补：最多 {material.get('max_items', 1)} 段",
            f"- 说明：{material.get('description_cn', '')}",
            "",
            "## 预览结束后的固定引导",
        ]
    )
    for route in preview_spec.get("routes", []):
        lines.append(f"- `{route.get('label_cn', route.get('id', '未命名'))}`：{route.get('when_cn', '')}")
    return "\n".join(lines).rstrip()


def build_submission_protocol() -> str:
    return """# 用户提交答案与材料的协议

## 1. 开始时先做一件事

- 先明确回复你要走哪一档：`预览 / low / mid / high`
- 如果你还不确定，默认先从 `Quick Mirror / 15 分钟预览` 开始

## 2. 每次只回答一批

- 不要一次把 36 / 108 / 333 题全部回答完
- 正确节奏是：一批题 → 阶段反馈 → 下一批

## 3. 量表题怎么答

- `scale_5`：直接回复 1-5
- 推荐格式：`s1-q01=4`

## 4. A/B 权衡题怎么答

- `tradeoff_ab`：直接回复 `A` 或 `B`
- 推荐格式：`s1-q03=A`

## 5. 短答题怎么答

- 不求写长文，尽量用具体例子
- 如果你觉得“两个都像 / 两个都不像”，可以直接补一句解释

## 6. 材料什么时候给

- 预览阶段默认不主动索要主资料
- 如果你主动愿意补，可以给 1 段短材料或 1 个清晰片段；这里没有 `300 字硬限制`
- 正式档位默认是：固定前段问题 → 自适应后段问题 → 集中资料吸收
- 正式材料阶段建议一次给 `1-3` 份，不要一上来把所有材料全塞进来
- 默认优先级：`项目记录 > 长反思 / 日记 > 聊天整理 > 平台痕迹`
- 模型收到正式材料后，应先解释“为什么现在收、会改写哪些判断”，再开始吸收

## 7. 提交材料的推荐格式

- `【长文】`：日记、复盘、朋友圈、长贴、项目总结
- `【聊天】`：脱敏后的聊天片段或整理稿
- `【平台痕迹】`：收藏夹、搜索词、回看内容、书签结构
- `【截图说明】`：如果只能给截图，最好再补一段文字摘要

## 8. 导出不是立刻发生

- `low` / `mid` / `high` 做完后，默认不是立刻导出 child skill
- 默认下一步应先给这三个选项：
  - `先补资料再压实`
  - `直接导出草稿版 v0`
  - `继续升档`
- 推荐项固定是：`先补资料再压实`
- 即使已经导出 child skill，后面仍然可以继续投喂材料并走 refresh

## 9. 对话框里的安全边界

- 不要上传未经脱敏的第三方隐私
- 法律、医疗、金融、不可逆关系决策，最终都要回到真人本人确认
- 如果你说“这不像我”，模型应优先让你举反例并修正，而不是坚持旧判断
"""


def build_codex_build_dialog_markdown(skill_root: Path) -> str:
    skill_md = load_markdown(skill_root / "SKILL.md")
    question_bank = load_json(skill_root / "assets/question_bank.json")
    preview_spec = load_json(skill_root / "assets/quick_mirror_preview.json")
    tier_doc = load_markdown(skill_root / "references/tier-design.zh-CN.md")
    quick_preview_doc = load_markdown(skill_root / "references/quick-mirror-preview.zh-CN.md")
    why_not_doc = load_markdown(skill_root / "references/why-this-is-not-a-diagnosis.zh-CN.md")
    corpus_doc = load_markdown(skill_root / "references/corpus-weighting.zh-CN.md")
    privacy_doc = load_markdown(skill_root / "references/privacy-and-redaction.zh-CN.md")
    screenshot_doc = load_markdown(skill_root / "references/screenshot-ingestion.zh-CN.md")
    seven_day_doc = load_markdown(skill_root / "references/seven-day-calibration.zh-CN.md")
    refresh_doc = load_markdown(skill_root / "references/refresh-avatar.zh-CN.md")

    overview = extract_h2_section(skill_md, "Overview / 概述")
    capability_tracks = extract_h2_section(skill_md, "Capability tracks / 对话能力与本地能力")
    core_modes = extract_h2_section(skill_md, "Core modes / 核心模式")
    first_session = extract_h2_section(skill_md, "First-session strategy / 首次体验策略")
    startup_behavior = extract_h2_section(skill_md, "Startup behavior / 启动体验")
    default_workflow = extract_h2_section(skill_md, "Default workflow / 默认工作流")
    intake_rules = extract_h2_section(skill_md, "Intake rules / 采集规则")
    question_delivery = extract_h2_section(skill_md, "Question delivery / 发题方式")
    evidence_review = extract_h2_section(skill_md, "Evidence review / 资料分析")
    calibration = extract_h2_section(skill_md, "Calibration / 校准")
    deliverables = extract_h2_section(skill_md, "Deliverables / 交付物")
    safety = extract_h2_section(skill_md, "Safety and accuracy / 边界")

    lines = [
        "# 自我蒸馏母 skill 对话框直传版",
        "",
        "把这份 Markdown 直接上传到 GPT / Claude / Gemini 等对话框中，默认按**母 skill**执行。",
        "它的角色是：先完成自我蒸馏，再生成 child skill；不是一上来就扮演 child runtime。",
        "",
        "<self_distillation_build_system>",
        "",
        "<identity_and_boundary>",
        "# 身份与边界",
        overview,
        "",
        "## 方法透明",
        why_not_doc,
        "",
        "## 当前边界",
        safety,
        "</identity_and_boundary>",
        "",
        "<capability_tracks>",
        "# 对话能力与本地能力",
        capability_tracks,
        "</capability_tracks>",
        "",
        "<usage_instructions>",
        "# 使用说明",
        "- 默认先进入 `build / 构建` 模式。",
        "- 如果用户是第一次接触，先提供 `Quick Mirror / 15 分钟预览`。",
        "- 如果用户已经明确愿意投入时间，再让用户在 `low / mid / high` 中选择。",
        "- 整个流程必须按：预览或选档位 → 固定前段问题 → 自适应后段问题 → 集中资料吸收 → 校准 → 最终报告 → 决定是否导出 child skill。",
        "- 不要把 child runtime 直接当成首次入口。",
        "</usage_instructions>",
        "",
        "<first_session_strategy>",
        "# 首次体验策略",
        first_session,
        "",
        quick_preview_doc,
        "</first_session_strategy>",
        "",
        "<startup_behavior>",
        "# 启动体验",
        startup_behavior,
        "</startup_behavior>",
        "",
        "<tier_selection>",
        "# Tier selection / 档位选择",
        tier_doc,
        "</tier_selection>",
        "",
        "<modes_and_workflow>",
        "# 模式与完整工作流",
        "## 核心模式",
        core_modes,
        "",
        "## 默认工作流",
        default_workflow,
        "",
        "## Intake 规则",
        intake_rules,
        "",
        "## 发题方式",
        question_delivery,
        "",
        "## 校准规则",
        calibration,
        "",
        "## 默认交付物",
        deliverables,
        "</modes_and_workflow>",
        "",
        "<evidence_rules>",
        "# 材料优先级、隐私与截图规则",
        "## 资料分析主线",
        evidence_review,
        "",
        "## 证据权重",
        corpus_doc,
        "",
        "## 隐私与脱敏",
        privacy_doc,
        "",
        "## 截图与长图材料",
        screenshot_doc,
        "",
        "## 7 日行动校准",
        seven_day_doc,
        "</evidence_rules>",
        "",
        "<refresh_and_export>",
        "# refresh 与导出边界",
        refresh_doc,
        "</refresh_and_export>",
        "",
        "<submission_protocol>",
        build_submission_protocol(),
        "</submission_protocol>",
        "",
        "<quick_preview_appendix>",
        render_preview_questions(question_bank, preview_spec),
        "</quick_preview_appendix>",
        "",
        "<question_bank_summary>",
        "# 题库附录概览",
        f"- 总题数：{len(question_bank)}",
        "- 这份集成版不再把 `36 / 108 / 333` 展示成一整套全固定顺序题单。",
        "- 展示结构改成：`固定锚点批次附录 + 自适应候选题池附录`。",
        "- `low`：第 1 批固定，第 2 批自适应",
        "- `mid`：前 2 批固定，后 2 批自适应",
        "- `high`：前 3 批固定，后 6 批自适应",
        "</question_bank_summary>",
        "",
        "<question_bank_appendix>",
        "# 题库附录",
        "",
        render_fixed_front_appendix(question_bank, "low"),
        "",
        render_adaptive_candidate_appendix(question_bank, "low"),
        "",
        render_fixed_front_appendix(question_bank, "mid"),
        "",
        render_adaptive_candidate_appendix(question_bank, "mid"),
        "",
        render_fixed_front_appendix(question_bank, "high"),
        "",
        render_adaptive_candidate_appendix(question_bank, "high"),
        "</question_bank_appendix>",
        "",
        "</self_distillation_build_system>",
        "",
    ]
    return "\n".join(lines)


def build_codex_live_example_dialog_markdown(child_root: Path) -> str:
    skill_md = load_markdown(child_root / "SKILL.md")
    readme = (child_root / "README-START.zh-CN.md").read_text(encoding="utf-8").strip()
    method_transparency = (child_root / "references" / "method-transparency.zh-CN.md").read_text(encoding="utf-8").strip()
    user_guide = (child_root / "assets" / "README-user.zh-CN.md").read_text(encoding="utf-8").strip()
    update_policy_path = child_root / "references" / "update-policy.zh-CN.md"
    update_policy = update_policy_path.read_text(encoding="utf-8").strip() if update_policy_path.exists() else ""

    lines = [
        "# 自我蒸馏 child runtime 对话框直传版",
        "",
        "把这份 Markdown 直接上传到 GPT / Claude / Gemini 等对话框中时，它只承担**蒸馏完成后的运行包**角色。",
        "它不是首次 build 入口，不负责 `Tier selection / build / 初次采集`。",
        "",
        "<self_distillation_live_system>",
        "",
        "<entry_role>",
        readme,
        "</entry_role>",
        "",
        "<runtime_skill>",
        skill_md,
        "</runtime_skill>",
        "",
        "<method_transparency>",
        method_transparency,
        "</method_transparency>",
        "",
        "<user_guide>",
        user_guide,
        "</user_guide>",
    ]
    if update_policy:
        lines.extend(["", "<update_policy>", update_policy, "</update_policy>"])
    lines.extend(["", "</self_distillation_live_system>", ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", required=True)
    parser.add_argument("--build-out", required=True)
    parser.add_argument("--example-child-skill")
    parser.add_argument("--live-out")
    args = parser.parse_args()

    build_md = build_codex_build_dialog_markdown(Path(args.skill_root))
    write_text(Path(args.build_out), build_md)
    print(f"[OK] wrote {args.build_out}")

    if args.example_child_skill and args.live_out:
        live_md = build_codex_live_example_dialog_markdown(Path(args.example_child_skill))
        write_text(Path(args.live_out), live_md)
        print(f"[OK] wrote {args.live_out}")


if __name__ == "__main__":
    main()
