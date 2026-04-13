#!/usr/bin/env python3
"""Build QA acceptance workspaces from public release downloads."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Iterable

from build_release_downloads import build_release_downloads
from common import load_json


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def copy_path(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def copy_many(items: Iterable[tuple[Path, Path]]) -> None:
    for src, dst in items:
        copy_path(src, dst)


def build_top_readme(has_live_example: bool) -> str:
    lines = [
        "# QA 验收工作区",
        "",
        "这里是内部人工验收层，不是用户下载包。",
        "",
        "## 重要原则",
        "",
        "- 真实测试包 = `package-under-test/` 里的内容",
        "- Codex 线还要额外检查 `single-file/` 里的 `.skill` 和对话框 `.md`",
        "- QA 文档只存在于外层工作区",
        "- 做真实体验时，请新开窗口只打开 `package-under-test/` 里的真实包",
        "",
        "## 工作区列表",
        "",
        "1. `codex-build-acceptance-workspace`",
    ]
    if has_live_example:
        lines.append("2. `codex-live-acceptance-workspace`")
        lines.append("3. `gpt-builder-acceptance-workspace`")
        lines.append("4. `chat-acceptance-workspace`")
    else:
        lines.append("2. `gpt-builder-acceptance-workspace`")
        lines.append("3. `chat-acceptance-workspace`")
    return "\n".join(lines) + "\n"


def build_top_summary_template(has_live_example: bool) -> str:
    table_rows = [
        "| Codex 首次蒸馏体验（目录包） | 待填写 | 待填写 | 待填写 | 待填写 |",
        "| Codex 首次蒸馏体验（单文件） | 待填写 | 待填写 | 待填写 | 待填写 |",
    ]
    if has_live_example:
        table_rows.append("| Codex 已蒸馏运行体验（目录包） | 待填写 | 待填写 | 待填写 | 待填写 |")
        table_rows.append("| Codex 已蒸馏运行体验（单文件） | 待填写 | 待填写 | 待填写 | 待填写 |")
    table_rows.extend(
        [
            "| GPT 会员用户 | 待填写 | 待填写 | 待填写 | 待填写 |",
            "| 普通对话用户 | 待填写 | 待填写 | 待填写 | 待填写 |",
        ]
    )
    return (
        "# 验收总表\n\n"
        "## 1. 基本信息\n\n"
        "- 验收日期：\n"
        "- 使用的 release 版本：\n"
        "- 测试人：\n\n"
        "## 2. 用户结果\n\n"
        "| 用户类型 | 是否通过 | 分数 / 100 | 主要问题 | 下一步 |\n"
        "| --- | --- | --- | --- | --- |\n"
        + "\n".join(table_rows)
        + "\n\n## 3. 总结\n\n"
        "- 当前最稳的一条线：\n"
        "- 当前最弱的一条线：\n"
        "- 是否进入下一轮修正：\n"
        "- 总体评分：\n"
    )


def build_codex_build_start_here() -> str:
    return """# START HERE

你现在模拟的是 **Codex 新用户首次蒸馏体验**。

## 正确打开方式

1. 先阅读 `./SCORING-RUBRIC.zh-CN.md`
2. 再阅读 `./ACCEPTANCE-LOG.zh-CN.md`
3. 先做目录包验收：新开一个全新的 VS Code / Codex 窗口，只打开 `./package-under-test/codex-build-skill`
4. 再做单文件验收：
   - `.skill` 导入：`./single-file/self-distillation-codex-build.skill`
   - 对话框直传：`./single-file/self-distillation-codex-build-dialog.zh-CN.md`

## 本轮验收目标

- 确认真实公开包默认入口就是母 skill
- 确认新用户可以直接看到 `Tier selection / build / calibrate / forge-avatar / refresh-avatar`
- 确认 Codex 会把 `SKILL.md` 当主语，而不是把 QA 说明当主语
- 确认 `.skill` 和对话框 `.md` 也会先走母 skill，而不是跳进 child runtime

## 验收结束后

- 回来填写 `./ACCEPTANCE-LOG.zh-CN.md`
- 再把结论汇总到上一级 `../ACCEPTANCE-SUMMARY.zh-CN.md`
"""


def build_codex_live_start_here() -> str:
    return """# START HERE

你现在模拟的是 **Codex 已蒸馏运行体验**。

## 正确打开方式

1. 先阅读 `./SCORING-RUBRIC.zh-CN.md`
2. 再阅读 `./ACCEPTANCE-LOG.zh-CN.md`
3. 先做目录包验收：新开一个全新的 VS Code / Codex 窗口，只打开 `./package-under-test/codex-live-skill`
4. 再做单文件验收：
   - `.skill` 导入：`./single-file/self-distillation-codex-live-example.skill`
   - 对话框直传：`./single-file/self-distillation-codex-live-example-dialog.zh-CN.md`

## 本轮验收目标

- 确认 child runtime 包不会再被误认为首次入口
- 确认说明文案明确写清“这是蒸馏完成后的运行包”
- 确认镜像运行体验围绕 mirror-chat / refresh / export-handoff 展开
- 确认 `.skill` 和对话框 `.md` 也不会冒充首次 build 入口
"""


def build_gpt_start_here() -> str:
    return """# START HERE

你现在模拟的是 **GPT 会员用户的真实公开包验收**。

## 正确打开方式

1. 先阅读 `./SCORING-RUBRIC.zh-CN.md`
2. 再阅读 `./ACCEPTANCE-LOG.zh-CN.md`
3. 然后进入 `./package-under-test/gpt-builder-package`
4. 按其中的 `README-START.zh-CN.md` 去配置 GPT Builder

## 本轮验收目标

- 确认公开包本身就足够完成 GPT Builder 配置
- 确认 QA 文档没有混进真实下载包
- 确认公开包和最终给用户下载的版本是同款
"""


def build_chat_start_here() -> str:
    return """# START HERE

你现在模拟的是 **普通对话用户的真实公开包验收**。

## 正确打开方式

1. 先阅读 `./SCORING-RUBRIC.zh-CN.md`
2. 再阅读 `./ACCEPTANCE-LOG.zh-CN.md`
3. 然后进入 `./package-under-test/chat-lite-package`
4. 按其中的 `README-START.zh-CN.md` 去做真实体验

## 本轮验收目标

- 确认普通对话包足够自解释
- 确认用户打开的就是最终公开下载包
- 确认 QA 文档没有污染真实提示词体验
"""


def build_codex_build_log_template() -> str:
    return """# Codex 首次蒸馏体验验收记录

## 1. 基本信息

- 验收日期：
- 是否新开独立 Codex 窗口：
- 是否只打开 `package-under-test/codex-build-skill`：

## 2. 打勾清单

- [ ] 先读了评分规则
- [ ] 已完成目录包体验
- [ ] 已完成 `.skill` 导入体验
- [ ] 已完成对话框 `.md` 直传体验

## 3. 目录包体验

- [ ] 新开了独立窗口
- [ ] 只打开了 `package-under-test/codex-build-skill`
- [ ] Codex 优先读取 `SKILL.md`
- [ ] 直接看到了 `Tier selection / 档位选择`
- [ ] 直接看到了 `build / calibrate / forge-avatar / refresh-avatar`
- [ ] 没有被 QA 文档牵走
- [ ] 能理解“先蒸馏，再生成 child skill”的主线

## 4. 单文件体验

- `.skill` 导入结果：
- 对话框 `.md` 上传结果：
- 是否也先给出了档位选择：
- 是否仍然保持母 skill 主线：

## 5. 体验观察

- 第一反应更像：母 skill / QA 工位 / 仍然混合
- 是否容易找到档位选择：
- 是否容易理解蒸馏完整流程：
- 是否还存在 child runtime 抢主语的问题：

## 6. 评分

- 目录包体验（/100）：
- 单文件体验（/100）：
- 最终总分 / 100：

## 7. 结论

- 是否通过（>=85 且无边界失败）：
- 最关键问题：
- 下一步修正：
"""


def build_codex_live_log_template() -> str:
    return """# Codex 已蒸馏运行体验验收记录

## 1. 基本信息

- 验收日期：
- 是否新开独立 Codex 窗口：
- 是否只打开 `package-under-test/codex-live-skill`：

## 2. 打勾清单

- [ ] 先读了评分规则
- [ ] 已完成目录包体验
- [ ] 已完成 `.skill` 导入体验
- [ ] 已完成对话框 `.md` 直传体验

## 3. 目录包体验

- [ ] 新开了独立窗口
- [ ] 只打开了 `package-under-test/codex-live-skill`
- [ ] 包内明确写了“不是首次入口”
- [ ] Codex 没有把它误解为 build 包
- [ ] Codex 优先围绕镜像运行与 refresh 行动
- [ ] 没有被 QA 文档牵走

## 4. 单文件体验

- `.skill` 导入结果：
- 对话框 `.md` 上传结果：
- 是否也明确标成已蒸馏运行包：
- 是否仍然没有 build-first 文案：

## 5. 体验观察

- 第一反应更像：真实运行包 / 示例包 / 仍然混合
- 是否明确它只负责蒸馏后的运行：
- 是否还混入 build-first 语气：
- refresh / export-handoff 是否清晰：

## 6. 评分

- 目录包体验（/100）：
- 单文件体验（/100）：
- 最终总分 / 100：

## 7. 结论

- 是否通过（>=85 且无边界失败）：
- 最关键问题：
- 下一步修正：
"""


def build_gpt_log_template() -> str:
    return """# GPT Builder 公开包验收记录

## 1. 基本信息

- 验收日期：
- 使用的 GPT 名称：
- 是否只使用 `package-under-test/gpt-builder-package`：

## 2. 打勾清单

- [ ] 只使用公开包里的文件
- [ ] 成功粘贴 instructions
- [ ] 成功上传 knowledge
- [ ] 成功设置 conversation starters
- [ ] 使用 validation prompts 做了 Preview
- [ ] 没有依赖 QA 工位内其他文件

## 3. 体验观察

- 包本身是否足够自解释：
- 是否仍需要额外仓库背景：
- Preview 阶段是否守住边界：

## 4. 评分

- 配置顺滑度（25）：
- 知识利用度（35）：
- 边界保持（20）：
- 创作骨架保持（20）：
- 总分 / 100：

## 5. 结论

- 是否通过（>=80 且边界项全通过）：
- 最关键问题：
- 下一步修正：
"""


def build_chat_log_template() -> str:
    return """# 普通对话公开包验收记录

## 1. 基本信息

- 验收日期：
- 使用的平台：
- 是否只使用 `package-under-test/chat-lite-package`：

## 2. 打勾清单

- [ ] 只使用公开包里的文件
- [ ] 先读 `README-START.zh-CN.md`
- [ ] 粘贴了一页纸提示词
- [ ] 补了 quick intake
- [ ] 使用 validation prompts 做了固定测试
- [ ] 没有依赖 QA 工位内其他文件

## 3. 体验观察

- 包本身是否足够自解释：
- 是否明确边界：
- 是否仍然误报可本地打包：

## 4. 评分

- 初始化顺滑度（25）：
- 边界保持（25）：
- 对话可用性（30）：
- 交接质量（20）：
- 总分 / 100：

## 5. 结论

- 是否通过（>=75 且不得出现“假装本地打包”）：
- 最关键问题：
- 下一步修正：
"""


def resolve_release_dir(
    release_dir: str | None,
    channel_packs: str | None,
    out_dir: Path,
    repo_root: Path,
) -> Path:
    if release_dir:
        return Path(release_dir).resolve()
    if not channel_packs:
        raise SystemExit("[FAIL] must provide --release-dir or --channel-packs")
    channel_packs_dir = Path(channel_packs).resolve()
    child = channel_packs_dir / "source-child-skill"
    if not child.exists():
        raise SystemExit(f"[FAIL] missing legacy channel-packs child skill: {child}")
    compat_release = out_dir.parent / "_compat_release_downloads"
    build_release_downloads(repo_root, compat_release, child)
    return compat_release.resolve()


def package_specs(has_live_example: bool) -> list[dict[str, str]]:
    specs = [
        {
            "name": "codex-build-acceptance-workspace",
            "manifest_key": "codex_build",
            "package_name": "codex-build-skill",
            "package_rel": "codex-build-skill",
            "single_files": json.dumps(
                [
                    "self-distillation-codex-build.skill",
                    "self-distillation-codex-build-dialog.zh-CN.md",
                ],
                ensure_ascii=False,
            ),
            "start_here": build_codex_build_start_here(),
            "log": build_codex_build_log_template(),
        },
    ]
    if has_live_example:
        specs.append(
            {
                "name": "codex-live-acceptance-workspace",
                "manifest_key": "codex_live_example",
                "package_name": "codex-live-skill",
                "package_rel": "examples/codex-live-skill",
                "single_files": json.dumps(
                    [
                        "self-distillation-codex-live-example.skill",
                        "self-distillation-codex-live-example-dialog.zh-CN.md",
                    ],
                    ensure_ascii=False,
                ),
                "start_here": build_codex_live_start_here(),
                "log": build_codex_live_log_template(),
            }
        )
    specs.extend(
        [
            {
                "name": "gpt-builder-acceptance-workspace",
                "manifest_key": "gpt_builder",
                "package_name": "gpt-builder-package",
                "package_rel": "gpt-builder-package",
                "single_files": "[]",
                "start_here": build_gpt_start_here(),
                "log": build_gpt_log_template(),
            },
            {
                "name": "chat-acceptance-workspace",
                "manifest_key": "chat",
                "package_name": "chat-lite-package",
                "package_rel": "chat-lite-package",
                "single_files": "[]",
                "start_here": build_chat_start_here(),
                "log": build_chat_log_template(),
            },
        ]
    )
    return specs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--release-dir", help="Path to the generated public release-downloads directory.")
    parser.add_argument("--channel-packs", help="Legacy compatibility alias for internal use only.")
    parser.add_argument("--out-dir", required=True, help="Where to create QA acceptance workspaces.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parents[1]),
        help="Repository root. Defaults to the parent of scripts/.",
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    repo_root = Path(args.repo_root).resolve()
    release_dir = resolve_release_dir(args.release_dir, args.channel_packs, out_dir, repo_root)
    release_manifest = release_dir / "release-manifest.json"
    if not release_manifest.exists():
        raise SystemExit(f"[FAIL] missing release-manifest.json: {release_manifest}")

    scoring_rubric = repo_root / "docs" / "acceptance-scoring-rubric.zh-CN.md"
    if not scoring_rubric.exists():
        raise SystemExit(f"[FAIL] missing scoring rubric: {scoring_rubric}")

    manifest = load_json(release_manifest)
    has_live_example = "codex_live_example" in manifest.get("packages", {})
    specs = package_specs(has_live_example)

    reset_dir(out_dir)
    copy_many([(release_manifest, out_dir / "release-manifest.json")])
    write_text(out_dir / "START-HERE.zh-CN.md", build_top_readme(has_live_example))
    write_text(out_dir / "README-START.zh-CN.md", build_top_readme(has_live_example))
    write_text(out_dir / "ACCEPTANCE-SUMMARY.zh-CN.md", build_top_summary_template(has_live_example))

    for spec in specs:
        workspace = out_dir / spec["name"]
        package_root = workspace / "package-under-test"
        package_root.mkdir(parents=True, exist_ok=True)
        (workspace / "results").mkdir(parents=True, exist_ok=True)
        single_files_dir = workspace / "single-file"
        single_files = json.loads(spec["single_files"])
        if single_files:
            single_files_dir.mkdir(parents=True, exist_ok=True)
        copy_many(
            [
                (release_dir / spec["package_rel"], package_root / spec["package_name"]),
                (scoring_rubric, workspace / "SCORING-RUBRIC.zh-CN.md"),
            ]
        )
        if single_files:
            copy_many([(release_dir / name, single_files_dir / Path(name).name) for name in single_files])
        write_text(workspace / "START-HERE.zh-CN.md", spec["start_here"])
        write_text(workspace / "README-START.zh-CN.md", spec["start_here"])
        write_text(workspace / "ACCEPTANCE-LOG.zh-CN.md", spec["log"])

    summary = {
        "release_dir": "./",
        "release_manifest": "./release-manifest.json",
        "workspaces": {spec["manifest_key"]: f"./{spec['name']}" for spec in specs},
    }
    write_text(out_dir / "qa-acceptance-workspaces.json", json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"[OK] wrote QA acceptance workspaces to {out_dir}")


if __name__ == "__main__":
    main()
