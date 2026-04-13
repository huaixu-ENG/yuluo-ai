#!/usr/bin/env python3
"""Build a child avatar skill directory from distilled outputs."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Any

from common import confidence_bucket, load_json

TEMPLATE_SUFFIX = ".template"


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def template_root() -> Path:
    return repo_root() / "assets" / "avatar-skill-template"


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text or "digital-self-avatar"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_template(text: str, context: dict[str, str]) -> str:
    rendered = text
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)
    return rendered


def render_template_tree(source: Path, target: Path, context: dict[str, str]) -> None:
    for item in source.rglob("*"):
        if item.is_dir():
            continue
        rel = item.relative_to(source)
        out_rel = rel.with_name(rel.name[: -len(TEMPLATE_SUFFIX)]) if rel.name.endswith(TEMPLATE_SUFFIX) else rel
        out_path = target / out_rel
        write_text(out_path, render_template(item.read_text(encoding="utf-8"), context))
        if out_path.suffix == ".py":
            out_path.chmod(0o755)


def confidence_label(bucket: str) -> str:
    mapping = {"high": "高", "medium": "中", "low": "低"}
    return mapping.get(bucket, bucket)


def tendency_band(score: float) -> str:
    if score >= 65:
        return "高倾向区"
    if score <= 35:
        return "低倾向区"
    return "中间区"


def build_identity_summary_md(memory: dict[str, Any]) -> str:
    return (
        "# 身份摘要\n\n"
        f"{memory.get('identity_summary', '').strip()}\n\n"
        "把这份摘要当作当前工作模型，不要当作永远不会被新证据修正的最终真相。\n"
    )


def build_method_transparency(memory: dict[str, Any]) -> str:
    lines: list[str] = []
    dims = memory.get("dimensions", {})
    stable_lines: list[str] = []
    unstable_lines: list[str] = []
    for key, item in dims.items():
        label = item.get("label_zh", key)
        score = float(item.get("score", 50.0))
        bucket = str(item.get("confidence_bucket", confidence_bucket(float(item.get("confidence", 0.0)))))
        line = (
            f"- {label}：当前按“{tendency_band(score)}”理解，"
            f"描述词是“{item.get('qualitative_label', '待观察')}”，稳定度 {confidence_label(bucket)}。"
        )
        if bucket == "low":
            unstable_lines.append(line)
        else:
            stable_lines.append(line)

    if not stable_lines:
        stable_lines.append("- 当前还没有足够稳定的维度轮廓，建议把更多权重放在真实场景材料上。")
    if not unstable_lines:
        unstable_lines.append("- 当前没有额外标出的低稳定度维度，但仍需继续补反例与跨场景证据。")

    lines.append("# 方法透明说明")
    lines.append("")
    lines.append("## 1. 这是什么")
    lines.append("- 这是一份数字认知镜像的工程化工作模型，不是临床诊断，也不是经过验证的人格测量量表。")
    lines.append("- 目标是帮助镜像对话、决策镜像和创作协作更贴近本人，而不是制造“已经完全懂你”的幻觉。")
    lines.append("")
    lines.append("## 2. 结果该怎么读")
    lines.append(f"- 当前整体可信度只按等级读取：{confidence_label(str(memory.get('global_confidence_bucket', 'low')))}。")
    lines.append(f"- 对外成熟度只按进度带读取：{memory.get('external_progress_band', '待估计')}。")
    lines.append("- 维度结果优先按“高倾向区 / 中间区 / 低倾向区”理解，不把小数分当作精密测量结果。")
    lines.append("- 如果后续新增材料连续和当前结论相反，应优先重估，不要维护旧结论。")
    lines.append("")
    lines.append("## 3. 证据优先级")
    lines.append("- 更高权重：跨场景行为材料、连续 refresh、回答过的短校准题。")
    lines.append("- 中等权重：结构化问答、带上下文的长文本自述。")
    lines.append("- 更低权重：一次性印象、孤立片段、缺上下文截图。")
    lines.append("")
    lines.append("## 4. 当前较稳的轮廓")
    lines.extend(stable_lines[:6])
    lines.append("")
    lines.append("## 5. 当前仍不稳的轮廓")
    lines.extend(unstable_lines[:6])
    lines.append("")
    lines.append("## 6. 什么会推翻当前结论")
    lines.append("- 两个以上真实场景持续与当前结论相反。")
    lines.append("- 新材料进入后，短校准题回答稳定偏向另一侧。")
    lines.append("- refresh history 连续两轮都提示某一维度在收敛到新方向。")
    lines.append("")
    lines.append("## 7. 使用边界")
    lines.append("- 这份模型适合做认知镜像和协作辅助，不适合包装成科学测评真相。")
    lines.append("- 法律、医疗、金融、不可逆关系决策仍必须升级给真人本人。")
    lines.append("")
    return "\n".join(lines)


def build_source_ledger(
    memory_path: Path,
    kernel_path: Path,
    report_path: Path,
    micro_path: Path,
    launch_cn_path: Path,
    launch_en_path: Path,
) -> dict[str, Any]:
    return {
        "generated_from": "self-distillation",
        "memory_snapshot_source": memory_path.name,
        "agent_kernel_source": kernel_path.name,
        "report_source": report_path.name,
        "micro_calibration_source": micro_path.name,
        "launch_docs": [launch_cn_path.name, launch_en_path.name],
    }


def build_avatar_skill(
    memory_path: str | Path,
    kernel_path: str | Path,
    report_path: str | Path,
    micro_path: str | Path,
    launch_cn_path: str | Path,
    launch_en_path: str | Path,
    out_dir: str | Path,
    display_name: str = "数字分身",
    skill_name: str | None = None,
) -> Path:
    memory_path = Path(memory_path)
    kernel_path = Path(kernel_path)
    report_path = Path(report_path)
    micro_path = Path(micro_path)
    launch_cn_path = Path(launch_cn_path)
    launch_en_path = Path(launch_en_path)

    memory = load_json(memory_path)
    kernel = load_json(kernel_path)
    report_text = report_path.read_text(encoding="utf-8")
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    skill_name = skill_name or slugify(display_name)
    if "skill" in skill_name:
        skill_name = skill_name.replace("skill", "avatar").strip("-") or "digital-self-avatar"

    render_template_tree(
        template_root(),
        out_dir,
        {
            "avatar_skill_name": skill_name,
            "avatar_display_name": display_name,
        },
    )

    write_text(out_dir / "references" / "identity-summary.zh-CN.md", build_identity_summary_md(memory))
    write_text(out_dir / "references" / "mirror-report.zh-CN.md", report_text)
    write_text(out_dir / "references" / "method-transparency.zh-CN.md", build_method_transparency(memory))
    write_text(
        out_dir / "references" / "source-ledger.json",
        json.dumps(
            build_source_ledger(memory_path, kernel_path, report_path, micro_path, launch_cn_path, launch_en_path),
            ensure_ascii=False,
            indent=2,
        ),
    )
    write_text(out_dir / "references" / "memory-snapshot.json", json.dumps(memory, ensure_ascii=False, indent=2))
    write_text(out_dir / "references" / "agent-kernel.json", json.dumps(kernel, ensure_ascii=False, indent=2))
    write_text(
        out_dir / "references" / "micro-calibration-questions.json",
        json.dumps(load_json(micro_path), ensure_ascii=False, indent=2),
    )
    shutil.copyfile(launch_cn_path, out_dir / "references" / "launch-sheet.zh-CN.md")
    shutil.copyfile(launch_en_path, out_dir / "references" / "launch-sheet.en.md")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory", required=True)
    parser.add_argument("--kernel", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--micro", required=True)
    parser.add_argument("--launch-cn", required=True)
    parser.add_argument("--launch-en", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--display-name", default="数字分身")
    parser.add_argument("--skill-name")
    args = parser.parse_args()

    out = build_avatar_skill(
        memory_path=args.memory,
        kernel_path=args.kernel,
        report_path=args.report,
        micro_path=args.micro,
        launch_cn_path=args.launch_cn,
        launch_en_path=args.launch_en,
        out_dir=args.out_dir,
        display_name=args.display_name,
        skill_name=args.skill_name,
    )
    print(f"[OK] built child avatar skill at {out}")


if __name__ == "__main__":
    main()
