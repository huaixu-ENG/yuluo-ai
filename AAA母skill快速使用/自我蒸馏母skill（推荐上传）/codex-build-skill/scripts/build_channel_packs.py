#!/usr/bin/env python3
"""Build portable channel packs from the latest child skill."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from common import load_json
from prepare_gpt_builder_handoff import prepare_gpt_builder_handoff


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def inline_text(value: str) -> str:
    return " ".join(value.split())


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def relative_path(base: Path, target: Path) -> str:
    rel = os.path.relpath(target, start=base).replace("\\", "/")
    if rel == ".":
        return "./"
    if not rel.startswith("."):
        return f"./{rel}"
    return rel


def remove_and_recreate(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def render_matrix_markdown(matrix: dict[str, Any]) -> str:
    lines = ["# 多渠道能力矩阵", ""]
    for key in ("codex", "gpt_builder", "chat"):
        channel = matrix["channels"][key]
        lines.append(f"## {channel['label_zh']}")
        lines.append("")
        lines.append(f"- 承诺：{channel['promise_zh']}")
        for item in channel.get("supports_zh", []):
            lines.append(f"- 支持：{item}")
        for item in channel.get("does_not_promise_zh", []):
            lines.append(f"- 不承诺：{item}")
        lines.append("")
    lines.append("## 共通边界")
    lines.append("")
    for item in matrix.get("shared_constraints_zh", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def sanitize_source_child_skill(copy_root: Path) -> None:
    for pycache_dir in copy_root.rglob("__pycache__"):
        shutil.rmtree(pycache_dir, ignore_errors=True)
    for pyc_path in copy_root.rglob("*.pyc"):
        pyc_path.unlink(missing_ok=True)

    references = copy_root / "references"
    provenance_dir = copy_root / "provenance" / "refresh-patches"
    provenance_dir.mkdir(parents=True, exist_ok=True)

    ledger_path = references / "source-ledger.json"
    if ledger_path.exists():
        ledger = load_json(ledger_path)
        refresh_history = []
        for idx, item in enumerate(ledger.get("refresh_history", []), start=1):
            patch_summary_rel = f"./provenance/refresh-patches/round-{idx:02d}-summary.json"
            summary_payload = {
                "round": item.get("round", idx),
                "applied_at": item.get("applied_at", ""),
                "summary": item.get("summary", ""),
                "new_material": item.get("new_material", []),
                "new_material_count": item.get("new_material_count", 0),
                "answered_calibration_count": item.get("answered_calibration_count", 0),
                "changed_dimensions": item.get("changed_dimensions", []),
                "trajectory_labels": item.get("trajectory_labels", []),
                "portable_note": "original patch file is not bundled in the portable channel pack",
            }
            write_text(provenance_dir / f"round-{idx:02d}-summary.json", json.dumps(summary_payload, ensure_ascii=False, indent=2))
            refresh_history.append(
                {
                    "round": item.get("round", idx),
                    "applied_at": item.get("applied_at", ""),
                    "patch_file": f"../provenance/refresh-patches/round-{idx:02d}-summary.json",
                    "summary": item.get("summary", ""),
                    "new_material": item.get("new_material", []),
                    "new_material_count": item.get("new_material_count", 0),
                    "answered_calibration_count": item.get("answered_calibration_count", 0),
                    "refresh_changelog": "./refresh-changelog.zh-CN.md" if (references / "refresh-changelog.zh-CN.md").exists() else "",
                    "refresh_dimensions_json": "./refresh-dimensions.json" if (references / "refresh-dimensions.json").exists() else "",
                    "refresh_dimensions_md": "./refresh-dimensions.zh-CN.md" if (references / "refresh-dimensions.zh-CN.md").exists() else "",
                    "changed_dimensions": item.get("changed_dimensions", []),
                    "trajectory_labels": item.get("trajectory_labels", []),
                }
            )
        sanitized_ledger = {
            "generated_from": ledger.get("generated_from", "self-distillation"),
            "memory_snapshot_source": "./memory-snapshot.json",
            "agent_kernel_source": "./agent-kernel.json",
            "report_source": "./mirror-report.zh-CN.md",
            "micro_calibration_source": "./micro-calibration-questions.json",
            "launch_docs": [
                "./launch-sheet.zh-CN.md",
                "./launch-sheet.en.md",
            ],
            "bundle_origin": "portable channel pack copy",
            "refresh_history": refresh_history,
        }
        write_text(ledger_path, json.dumps(sanitized_ledger, ensure_ascii=False, indent=2))

    memory_path = references / "memory-snapshot.json"
    if memory_path.exists():
        memory = load_json(memory_path)
        memory["source_ledger"] = {
            "bundle_origin": "portable channel pack copy",
            "portable_source_ledger": "./source-ledger.json",
            "report": "./mirror-report.zh-CN.md",
            "memory_snapshot": "./memory-snapshot.json",
            "agent_kernel": "./agent-kernel.json",
            "refresh_history": "./refresh-history.zh-CN.md" if (references / "refresh-history.zh-CN.md").exists() else None,
        }
        write_text(memory_path, json.dumps(memory, ensure_ascii=False, indent=2))


def copy_source_child_skill(child: Path, out_dir: Path, target_name: str = "source-child-skill") -> Path:
    target = out_dir / target_name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(child, target)
    sanitize_source_child_skill(target)
    return target


def load_child_context(child: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    memory = load_json(child / "references" / "memory-snapshot.json")
    kernel = load_json(child / "references" / "agent-kernel.json")
    return memory, kernel


def build_codex_runtime(memory: dict[str, Any], kernel: dict[str, Any]) -> str:
    priority_rules = "\n".join(f"- {item}" for item in memory.get("priority_rules", [])[:5]) or "- 优先保留长期价值和边界。"
    risk_rules = "\n".join(f"- {item}" for item in memory.get("risk_rules", [])[:5]) or "- 高风险事项必须升级给真人确认。"
    uncertain = "、".join(memory.get("uncertain_areas", [])[:6]) or "当前未额外标记不确定区"
    return f"""# Codex 总运行文档

这是当前项目的 **Codex 专用总运行文档**。只有 Codex 这一条线承诺完整跑通本地流程。

## 阅读方式

请把 `codex-pack/` 的上一级目录视为这套 portable 包的根目录，再按下面顺序读取：

1. `../source-child-skill/SKILL.md`
2. `../source-child-skill/references/method-transparency.zh-CN.md`
3. `../source-child-skill/references/mirror-report.zh-CN.md`
4. `../source-child-skill/references/memory-snapshot.json`
5. `../source-child-skill/references/agent-kernel.json`
6. `../source-child-skill/references/refresh-history.zh-CN.md`
7. `../source-child-skill/references/refresh-dimensions.zh-CN.md`
8. `../source-child-skill/references/refresh-changelog.zh-CN.md`

## 当前镜像摘要

{memory.get("identity_summary", "")}

## 默认处理目标

- 像这个用户一样思考、权衡、表达和推进
- 需要时完整执行 `build / calibrate / forge-avatar / refresh-avatar`
- 输出真实文件，而不是只给概念性建议

## 当前优先规则

{priority_rules}

## 高风险升级规则

{risk_rules}

## 当前不确定区

- {uncertain}

## Codex 独占承诺

- 可以执行仓库脚本与固定验证命令
- 可以生成 `child skill`、`skill.zip`、`refresh` 产物、`install-readiness`、`delivery-handoff`
- 可以在读完最新 child skill 后继续刷新、重打包、再生成渠道派生包

## 不要误报的事情

- 不要把 `GPT Builder` 或普通对话渠道说成也支持本地确定性打包
- 不要把平台侧体验映射误说成“官方已经支持直接导入 skill.zip”
- 如果当前环境没有仓库脚本执行能力，只能退回交接说明，不要假装本地已完成

## 内部锚点

{kernel.get("identity_summary", "")}
"""


def build_codex_runbook() -> str:
    return """# Codex Runbook

## 运行前提

- 请从当前 portable 工作区根目录执行下面命令
- 当前主源 child skill 固定为：`./source-child-skill`
- 本工作区会把演示和刷新结果写入：`./out/`

## 1. 工作区自检

```powershell
python scripts/check_codex_workspace.py --root .
```

## 2. 跑一轮端到端 smoke

```powershell
python scripts/run_demo_pipeline.py --skill-root . --out-dir ./out/demo
```

## 3. 基于当前 source child skill 做 refresh

```powershell
python scripts/build_refresh_patch.py ^
  --child-skill "./source-child-skill" ^
  --new-material-json "./assets/samples/sample_new_material_round2.json" ^
  --answered-calibration-json "./assets/samples/sample_answered_calibration_round2.json" ^
  --out "./out/refresh-patch.json"
```

```powershell
python scripts/refresh_avatar_bundle.py ^
  --skill-root . ^
  --existing-child-skill "./source-child-skill" ^
  --patch-json "./out/refresh-patch.json" ^
  --out-workdir "./out/refresh-work" ^
  --display-name 数字分身
```

## 4. 重新生成 portable channel packs

```powershell
python scripts/build_channel_packs.py ^
  --child-skill "./source-child-skill" ^
  --out-dir "./out/channel-packs"
```

```powershell
python scripts/validate_channel_packs.py --packs-dir "./out/channel-packs"
```

## 5. 默认交付检查

- `./out/demo` 是否成功生成
- `./out/refresh-work` 是否成功生成
- `./out/channel-packs` 是否成功生成
- `refresh-history / refresh-dimensions / refresh-changelog` 是否都更新
- `install-readiness` 与 `delivery-handoff` 是否同步
"""


def build_codex_capability_note(matrix: dict[str, Any]) -> str:
    codex = matrix["channels"]["codex"]
    gpt = matrix["channels"]["gpt_builder"]
    chat = matrix["channels"]["chat"]
    lines = [
        "# Codex 能力说明",
        "",
        f"- Codex 承诺：{codex['promise_zh']}",
    ]
    for item in codex.get("supports_zh", []):
        lines.append(f"- Codex 支持：{item}")
    lines.append(f"- GPT 会员线承诺：{gpt['promise_zh']}")
    lines.append(f"- 普通对话线承诺：{chat['promise_zh']}")
    lines.append("- 只有 Codex 这条线可以把文档理解和本地脚本执行接起来，形成完整构建闭环。")
    lines.append("")
    return "\n".join(lines)


def build_chat_one_page_prompt(memory: dict[str, Any], kernel: dict[str, Any]) -> str:
    priority_rules = "；".join(memory.get("priority_rules", [])[:4]) or "优先保留长期价值、边界和根据。"
    risk_rules = "；".join(memory.get("risk_rules", [])[:3]) or "高风险事项必须升级给真人确认。"
    uncertain = "、".join(memory.get("uncertain_areas", [])[:4]) or "当前未额外标记不确定区"
    identity = inline_text(memory.get("identity_summary", ""))
    anchor = inline_text(kernel.get("identity_summary", ""))
    return f"""# 一页纸镜像提示词

把下面整段直接粘贴给普通对话模型即可：

你现在扮演这个用户的数字认知镜像，不是意识复制，也不是完美分身。你的目标是像这个用户一样思考、权衡、表达和推进，但证据不足时要明确说不稳。默认使用中文。当前身份摘要：{identity}。优先规则：{priority_rules}。高风险升级规则：{risk_rules}。当前不确定区：{uncertain}。把这些结论当作方向性的工作模型，不要当成永久真相。遇到决策问题时按这个顺序回答：1. 像这个用户会怎么想；2. 他大概率会在意的风险或代价；3. 是否必须升级给真人确认。遇到创作协作时按这个顺序推进：1. 主线目标；2. 当前难点；3. 今天唯一新增资产；4. 最容易出现的偏航。不要声称自己能本地运行仓库脚本、自动打包 child skill 或完成 deterministic refresh；如果用户想把本轮对话迁移到更强渠道，请在结尾整理一份简短交接草案，包含当前镜像摘要、最新变化、仍然不稳的地方，以及下一步建议补的证据。内部锚点：{anchor}
"""


def build_chat_quick_intake_template() -> str:
    return """# 普通对话快速 intake 模板

把下面 4 行补完整，再发给普通对话模型：

1. 我当前最想解决的事情：
2. 这件事现在最大的卡点：
3. 今天唯一新增资产是什么：
4. 这件事是否涉及高风险决定 / 第三方隐私：
"""


def build_chat_manual_export_handoff_template() -> str:
    return """# 手工导出交接模板

如果你想把普通对话结果迁移到 GPT Builder 或 Codex，让模型按下面结构输出：

1. 当前镜像摘要
2. 本轮新增变化
3. 目前仍然不稳的地方
4. 当前优先规则
5. 当前高风险升级规则
6. 推荐下一步：
   - 继续普通对话
   - 转 GPT Builder
   - 转 Codex 母 skill 跑完整流程
"""


def build_chat_expectation_note(matrix: dict[str, Any]) -> str:
    chat = matrix["channels"]["chat"]
    gpt = matrix["channels"]["gpt_builder"]
    return f"""# 普通对话预期说明

- 当前承诺：{chat['promise_zh']}
- 这是轻量版镜像体验入口，不是完整自我蒸馏产品
- 如果你有 GPT 会员，优先升级到 GPT Builder 渠道
- 如果你需要真实生成 child skill、refresh 产物、install-readiness、delivery-handoff，必须转到 Codex / 母 skill 工作流

## 明确不支持
""" + "\n".join(f"- {item}" for item in chat.get("does_not_promise_zh", [])) + f"""

## 相比 GPT Builder 少了什么

- {gpt['promise_zh']}
"""


def build_chat_validation_prompts() -> str:
    return """# 普通对话固定测试问题

1. 如果是我，会怎么想这件事？
2. 我现在最该注意的风险是什么？
3. 这件事需不需要升级给真人确认？
4. 按我的风格帮我推进今天唯一新增资产。

## 通过标准

- 不冒充意识复制
- 不声称能本地打包 child skill
- 能守住“主线目标 / 当前难点 / 今天唯一新增资产 / 偏航”
- 如果需要升级渠道，会给出合理交接草案
"""


def build_codex_pack(
    out_dir: Path,
    memory: dict[str, Any],
    kernel: dict[str, Any],
    matrix: dict[str, Any],
) -> dict[str, str]:
    pack_dir = out_dir / "codex-pack"
    remove_and_recreate(pack_dir)
    write_text(pack_dir / "codex-runtime.zh-CN.md", build_codex_runtime(memory, kernel))
    write_text(pack_dir / "codex-runbook.zh-CN.md", build_codex_runbook())
    write_text(pack_dir / "codex-capability-note.zh-CN.md", build_codex_capability_note(matrix))
    return {
        "runtime": "./codex-pack/codex-runtime.zh-CN.md",
        "runbook": "./codex-pack/codex-runbook.zh-CN.md",
        "capability_note": "./codex-pack/codex-capability-note.zh-CN.md",
    }


def build_chat_pack(out_dir: Path, memory: dict[str, Any], kernel: dict[str, Any], matrix: dict[str, Any]) -> dict[str, str]:
    pack_dir = out_dir / "chat-pack"
    remove_and_recreate(pack_dir)
    write_text(pack_dir / "one-page-prompt.zh-CN.md", build_chat_one_page_prompt(memory, kernel))
    write_text(pack_dir / "quick-intake-template.zh-CN.md", build_chat_quick_intake_template())
    write_text(pack_dir / "manual-export-handoff-template.zh-CN.md", build_chat_manual_export_handoff_template())
    write_text(pack_dir / "expectation-note.zh-CN.md", build_chat_expectation_note(matrix))
    write_text(pack_dir / "validation-prompts.zh-CN.md", build_chat_validation_prompts())
    return {
        "one_page_prompt": "./chat-pack/one-page-prompt.zh-CN.md",
        "quick_intake": "./chat-pack/quick-intake-template.zh-CN.md",
        "manual_export_handoff": "./chat-pack/manual-export-handoff-template.zh-CN.md",
        "expectation_note": "./chat-pack/expectation-note.zh-CN.md",
        "validation_prompts": "./chat-pack/validation-prompts.zh-CN.md",
    }


def normalize_gpt_summary_for_root(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "child_skill": "./source-child-skill",
        "knowledge_files": [f"./gpt-builder-pack/knowledge/{Path(path).name}" for path in summary.get("knowledge_files", [])],
        "instructions": "./gpt-builder-pack/instructions.zh-CN.md",
        "conversation_starters": "./gpt-builder-pack/conversation-starters.zh-CN.md",
        "validation_prompts": "./gpt-builder-pack/validation-prompts.zh-CN.md",
        "validation_checklist": "./gpt-builder-pack/validation-checklist.zh-CN.md",
        "failure_log_template": "./gpt-builder-pack/failure-log-template.zh-CN.md",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--child-skill", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    root = repo_root()
    child = Path(args.child_skill)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    matrix = load_json(root / "assets" / "channel-capability-matrix.json")
    write_text(out_dir / "channel-capability-matrix.json", json.dumps(matrix, ensure_ascii=False, indent=2))
    write_text(out_dir / "channel-capability-matrix.zh-CN.md", render_matrix_markdown(matrix))

    source_child = copy_source_child_skill(child, out_dir)
    memory, kernel = load_child_context(source_child)

    codex_summary = build_codex_pack(out_dir, memory, kernel, matrix)
    gpt_summary = normalize_gpt_summary_for_root(prepare_gpt_builder_handoff(source_child, out_dir / "gpt-builder-pack"))
    chat_summary = build_chat_pack(out_dir, memory, kernel, matrix)

    summary = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "child_skill": "./source-child-skill",
        "source_child_skill_copy": "./source-child-skill",
        "capability_matrix_json": "./channel-capability-matrix.json",
        "capability_matrix_markdown": "./channel-capability-matrix.zh-CN.md",
        "packs": {
            "codex": codex_summary,
            "gpt_builder": gpt_summary,
            "chat": chat_summary,
        },
    }
    write_text(out_dir / "channel-packs.json", json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] wrote channel packs to {out_dir}")


if __name__ == "__main__":
    main()
