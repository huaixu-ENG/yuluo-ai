#!/usr/bin/env python3
"""Build a simplified end-user release package from public release downloads."""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path
from typing import Any

from common import load_json


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def copy_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def require_file(path: Path) -> None:
    if not path.exists() or not path.is_file():
        raise SystemExit(f"[FAIL] missing required file: {path}")


def build_readme(metadata: dict[str, Any]) -> str:
    author_lines = "\n".join(f"- {line}" for line in metadata["author_bio_lines"])
    return f"""# {metadata['readme_title']}

这是一个面向真实用户的公开下载包。

## 它能做什么

- 先做 `Quick Mirror / 15 分钟预览`
- 再进入 `见己 36 / low`、`百镜 108 / mid`、`九渊 333 / high`
- 先完成题目，再进入集中资料吸收
- 产出镜像摘要、阶段反馈、最终镜像、child skill 导出交接

## 文件说明

- `{metadata['skill_filename']}`：给 Claude 或支持 `.skill` 导入的工具
- `{metadata['dialog_markdown_filename']}`：给 GPT / Claude / Gemini 普通对话框
- `DISCLAIMER.zh-CN.md`：用户边界、隐私、风险说明

## 使用方法

1. 如果你用 Claude skill 模块，优先导入 `{metadata['skill_filename']}`
2. 如果你用普通对话框，优先上传 `{metadata['dialog_markdown_filename']}`
3. 第一轮先走 `Quick Mirror / 15 分钟预览`
4. 预览后再决定：继续 `low` / 直接 `mid` / 先只带走一页镜像摘要
5. 正式档位默认顺序是：固定前段问题 → 自适应后段问题 → 集中资料吸收 → 校准 → 决定是否导出

## 首轮启动应该是什么样

- 理想状态下，你只要说一句：`运行这个技能`
- 模型的第一轮回复应该是：
  - 先用一句话说明这是“先蒸馏、后导出”的母 skill
  - 再用一句话说明默认先从 `Quick Mirror / 15 分钟预览` 开始
  - 然后**直接发第一组问题**
- 它不应该先连续几轮说：
  - “我先读一下 SKILL.md”
  - “我先确认这是不是命令型技能”
  - “我在看脚本和说明文件”

## 什么时候给资料

- 预览阶段默认不主动索要主资料
- 如果你主动想补，可以给 1 段短材料或 1 个清晰片段；这里没有 `300 字硬限制`
- 正式档位完成问题后，再集中提交 `1-3` 份材料
- 默认优先级：`项目记录 > 长反思 / 日记 > 聊天整理 > 平台痕迹`

## 为什么现在才收资料

- 先做题，是为了先建立一个可比的结构基线
- 再收资料，是为了让材料去改写真正不稳和真正重要的地方
- 这样能减少“只凭一段材料就把整个人说死”的风险

## 导出之后还能不能继续喂

- 可以
- child skill 不是结束版，而是后续持续吸收新材料的运行包
- 你之后仍然可以继续投喂日记、项目记录、聊天整理、平台痕迹
- child skill 会先吸收、再发短校准题、再准备 refresh 交接材料

## 边界提示

- 它不是意识复制
- 它不是临床诊断
- 它不是严格心理测量工具
- 法律、医疗、金融、不可逆关系决策必须回到真人
- 对话里能做的是提问、材料分析、阶段反馈、校准与导出交接
- 真正的脚本运行、`skill.zip` 打包与重打包，仍属于本地脚本或外部工作流

## 关于作者

- {metadata['author_name']}
{author_lines}
"""


def build_disclaimer(metadata: dict[str, Any]) -> str:
    return f"""# {metadata['disclaimer_title']}

## 1. 这是什么

这套 skill 是一个**认知工程工作模型**。

它会通过结构化提问、材料分析、矛盾校准和阶段反馈，帮助你提炼一个可协作、可更新的数字认知镜像。

## 2. 这不是什么

它不是：

- 意识复制
- 临床诊断
- 人格真相揭示器
- 经过严格心理测量学验证的标准量表

## 3. 隐私与上传建议

- 上传前请先脱敏第三方隐私
- 聊天、截图、收藏、搜索记录等材料，优先转成整理后的文字
- 如果必须上传截图，建议补一段文字摘要

## 4. 高风险边界

- 法律、医疗、金融、不可逆关系决策，必须回到真人本人确认
- 当结果和你的真实感受冲突时，应优先补充反例和修正，而不是硬套旧结论

## 5. 平台能力边界

### 对话里能做什么

- 选择预览或正式档位
- 回答问题
- 上传材料
- 获得阶段反馈、镜像摘要和导出交接材料

### 本地脚本或工作流才能做什么

- 运行 Python 脚本
- 生成或重打包 `skill.zip`
- 做 deterministic refresh / export

## 作者信息

- {metadata['author_name']}
- 本说明的目的是保护使用者，而不是制造法律恐吓。
"""


def build_license(metadata: dict[str, Any]) -> str:
    return f"""MIT License

Copyright (c) {metadata['copyright_year']} {metadata['copyright_holder']}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def build_portal_readme() -> str:
    return """# 中文用户入口

这里是给真实用户和真实测试使用的中文入口层，不是工程缓存层。

## 你该打开哪里

- 想下载给普通用户：`./用户下载包/self-distillation用户版`
- 想做母 skill 真实体验：`./实验入口/母skill真实体验`
- 想看蒸馏完成后的运行示例：`./实验入口/子skill运行示例`

## 说明

- 这些中文目录是为了让你不用先理解 `phase15-*`、`release-downloads`、`qa-acceptance-workspaces` 这些工程层名字。
- 工程层英文目录仍然保留给脚本和维护使用。
"""


def build_experiment_readme() -> str:
    return """# 中文实验入口

## 目录说明

- `母skill真实体验`：第一次体验自我蒸馏时打开这个文件夹
- `子skill运行示例`：想看蒸馏完成后的运行包时打开这个文件夹

## 使用建议

- 做 Codex 首次体验时，只打开 `母skill真实体验`
- 不要一边开英文工程目录，一边测真实体验
"""


def validate_source_artifacts(skill_path: Path, dialog_path: Path) -> None:
    require_file(skill_path)
    require_file(dialog_path)
    if not zipfile.is_zipfile(skill_path):
        raise SystemExit(f"[FAIL] source .skill is not a valid zip-style archive: {skill_path}")
    text = dialog_path.read_text(encoding="utf-8")
    required_tokens = (
        "Quick Mirror / 15 分钟预览",
        "见己 36 / low",
        "百镜 108 / mid",
        "九渊 333 / high",
        "对话能力与本地能力",
        "先补资料再压实",
        "固定锚点批次附录",
        "自适应候选题池附录",
    )
    missing = [token for token in required_tokens if token not in text]
    if missing:
        raise SystemExit("[FAIL] dialog markdown missing required tokens:\n" + "\n".join(missing))


def build_user_release_package(release_dir: Path, out_dir: Path, metadata_path: Path) -> dict[str, str]:
    release_dir = release_dir.resolve()
    out_dir = out_dir.resolve()
    metadata = load_json(metadata_path.resolve())

    source_skill = release_dir / "self-distillation-codex-build.skill"
    source_dialog = release_dir / "self-distillation-codex-build-dialog.zh-CN.md"
    validate_source_artifacts(source_skill, source_dialog)

    reset_dir(out_dir)

    readme_path = out_dir / "README.md"
    disclaimer_path = out_dir / "DISCLAIMER.zh-CN.md"
    license_path = out_dir / metadata["license_filename"]
    target_skill = out_dir / metadata["skill_filename"]
    target_dialog = out_dir / metadata["dialog_markdown_filename"]

    write_text(readme_path, build_readme(metadata))
    write_text(disclaimer_path, build_disclaimer(metadata))
    write_text(license_path, build_license(metadata))
    copy_file(source_skill, target_skill)
    copy_file(source_dialog, target_dialog)

    return {
        "readme": str(readme_path),
        "disclaimer": str(disclaimer_path),
        "license": str(license_path),
        "skill": str(target_skill),
        "dialog_markdown": str(target_dialog),
    }


def build_cn_entry_dirs(release_dir: Path, user_release_dir: Path, entry_root: Path) -> dict[str, str]:
    entry_root = entry_root.resolve()
    user_root = entry_root / "用户下载包"
    experiment_root = entry_root / "实验入口"
    user_package_dir = user_root / "self-distillation用户版"
    build_entry_dir = experiment_root / "母skill真实体验"
    live_entry_dir = experiment_root / "子skill运行示例"

    user_root.mkdir(parents=True, exist_ok=True)
    experiment_root.mkdir(parents=True, exist_ok=True)
    write_text(entry_root / "README-START.zh-CN.md", build_portal_readme())
    write_text(experiment_root / "README-START.zh-CN.md", build_experiment_readme())

    copy_tree(user_release_dir, user_package_dir)
    copy_tree(release_dir / "codex-build-skill", build_entry_dir)

    results = {
        "entry_root": str(entry_root),
        "user_package_dir": str(user_package_dir),
        "build_entry_dir": str(build_entry_dir),
    }

    live_source = release_dir / "examples" / "codex-live-skill"
    if live_source.exists():
        copy_tree(live_source, live_entry_dir)
        results["live_entry_dir"] = str(live_entry_dir)

    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--release-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--entry-root",
        help="Optional Chinese user-entry root such as ./out . When provided, builds 用户下载包/ and 实验入口/ wrappers.",
    )
    parser.add_argument(
        "--metadata",
        default="assets/user_release_metadata.json",
        help="Path to the user-facing release metadata JSON.",
    )
    args = parser.parse_args()

    result = build_user_release_package(
        Path(args.release_dir),
        Path(args.out_dir),
        Path(args.metadata),
    )
    if args.entry_root:
        entry_result = build_cn_entry_dirs(
            Path(args.release_dir),
            Path(args.out_dir),
            Path(args.entry_root),
        )
        result.update(entry_result)
    print(f"[OK] wrote user release package to {Path(args.out_dir).resolve()}")
    for key, value in result.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
