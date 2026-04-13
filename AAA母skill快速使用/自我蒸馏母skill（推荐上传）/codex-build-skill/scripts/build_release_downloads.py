#!/usr/bin/env python3
"""Build public release downloads with mother-skill-first packaging."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from build_channel_packs import (
    build_chat_expectation_note,
    build_chat_one_page_prompt,
    build_chat_quick_intake_template,
    build_chat_validation_prompts,
    copy_source_child_skill,
    load_child_context,
)
from build_dialog_markdown import (
    build_codex_build_dialog_markdown,
    build_codex_live_example_dialog_markdown,
)
from common import load_json
from prepare_gpt_builder_handoff import prepare_gpt_builder_handoff


CODEX_BUILD_ZIP_NAME = "self-distillation-codex-build.zip"
CODEX_BUILD_SKILL_ARCHIVE_NAME = "self-distillation-codex-build.skill"
CODEX_BUILD_DIALOG_NAME = "self-distillation-codex-build-dialog.zh-CN.md"
CODEX_LIVE_EXAMPLE_ZIP_NAME = "self-distillation-codex-live-example.zip"
CODEX_LIVE_EXAMPLE_SKILL_ARCHIVE_NAME = "self-distillation-codex-live-example.skill"
CODEX_LIVE_EXAMPLE_DIALOG_NAME = "self-distillation-codex-live-example-dialog.zh-CN.md"
GPT_ZIP_NAME = "self-distillation-gpt-builder.zip"
CHAT_ZIP_NAME = "self-distillation-chat-lite.zip"
BUNDLE_ZIP_NAME = "self-distillation-release-bundle.zip"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_directory(path: Path) -> str:
    digest = hashlib.sha256()
    for file_path in sorted(item for item in path.rglob("*") if item.is_file()):
        rel = file_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(b"\0")
        with file_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        digest.update(b"\0")
    return digest.hexdigest()


def zip_directory(source_dir: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(item for item in source_dir.rglob("*") if item.is_file()):
            arcname = Path(source_dir.name) / file_path.relative_to(source_dir)
            archive.write(file_path, arcname.as_posix())


def zip_bundle(base_dir: Path, zip_path: Path, items: list[Path]) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for item in items:
            if item.is_dir():
                for file_path in sorted(entry for entry in item.rglob("*") if entry.is_file()):
                    arcname = file_path.relative_to(base_dir)
                    archive.write(file_path, arcname.as_posix())
            else:
                archive.write(item, item.relative_to(base_dir).as_posix())


def build_download_start(has_live_example: bool) -> str:
    lines = [
        "# 下载包使用说明",
        "",
        "这是当前自我蒸馏项目的公开下载层，不包含内部 QA 工位。",
        "",
        "## 首次使用建议",
        "",
        "- 如果你是第一次接触这套 skill，先走 `Quick Mirror / 15 分钟预览`。",
        "- 预览后再决定：`继续 low` / `直接 mid` / `先只带走一页镜像摘要`。",
        "- 正式档位默认顺序是：固定前段问题 → 自适应后段问题 → 集中资料吸收 → 校准 → 决定是否导出。",
        "- `low` 做完后默认不是立刻导出，推荐下一步固定是 `先补资料再压实`。",
        "",
        "## 你该打开哪个包",
        "",
        "- 如果你是第一次使用 Codex：首选目录包 `./codex-build-skill/`",
        f"- 如果你使用支持 `.skill` 导入的工具：导入 `./{CODEX_BUILD_SKILL_ARCHIVE_NAME}`",
        f"- 如果你使用 GPT / Claude / Gemini 等对话框：上传 `./{CODEX_BUILD_DIALOG_NAME}`",
    ]
    if has_live_example:
        lines.extend(
            [
                "- 如果你是 GPT 会员：打开 `./gpt-builder-package/README-START.zh-CN.md`",
                "- 如果你是普通对话用户：打开 `./chat-lite-package/README-START.zh-CN.md`",
                "- 如果你只想看“蒸馏完成后的分身长什么样”：打开 `./examples/codex-live-skill/README-START.zh-CN.md`",
                f"- 如果你想导入蒸馏完成后的示例运行包：使用 `./{CODEX_LIVE_EXAMPLE_SKILL_ARCHIVE_NAME}` 或 `./{CODEX_LIVE_EXAMPLE_DIALOG_NAME}`",
            ]
        )
    lines.extend(
        [
            "",
            "## 下载方式",
            "",
            f"- 新用户默认 Codex 包：`./{CODEX_BUILD_ZIP_NAME}`",
            f"- 新用户单文件 `.skill`：`./{CODEX_BUILD_SKILL_ARCHIVE_NAME}`",
            f"- 新用户对话框直传版：`./{CODEX_BUILD_DIALOG_NAME}`",
        ]
    )
    if has_live_example:
        lines.extend(
            [
                f"- 已蒸馏示例运行包：`./{CODEX_LIVE_EXAMPLE_ZIP_NAME}`",
                f"- 已蒸馏示例 `.skill`：`./{CODEX_LIVE_EXAMPLE_SKILL_ARCHIVE_NAME}`",
                f"- 已蒸馏示例对话框版：`./{CODEX_LIVE_EXAMPLE_DIALOG_NAME}`",
                f"- GPT Builder 包：`./{GPT_ZIP_NAME}`",
                f"- 普通对话包：`./{CHAT_ZIP_NAME}`",
            ]
        )
    lines.extend(
        [
            f"- 一次下全套：`./{BUNDLE_ZIP_NAME}`",
            "",
            "## 入口矩阵",
            "",
            "- Claude skill 模块：`self-distillation-codex-build.skill`",
            "- GPT / Claude / Gemini 普通对话框：`self-distillation-codex-build-dialog.zh-CN.md`",
            "- Codex / 本地 IDE：`codex-build-skill/` 或 `self-distillation-codex-build.zip`",
            "- 只看最终成品示例：`codex-live-example.*`",
            "",
            "## 关键边界",
            "",
            "- 新用户首次体验，请先用 `codex-build-skill` 完成蒸馏，再生成 child skill。",
            "- 对话环境里能完成的是提问、校准、镜像和导出交接；真正的 `skill.zip` 打包仍属于本地脚本或工作流。",
            "- `codex-live-skill` 只是蒸馏完成后的结果样例，不是首次入口。",
            "- 内部 `qa-acceptance-workspaces` 只给验收，不是用户下载包。",
        ]
    )
    return "\n".join(lines) + "\n"


def build_codex_build_readme() -> str:
    return """# Codex 母 Skill 入口

这个文件夹是给 **第一次使用 Codex 的真实用户** 的公开下载包。

## 使用顺序

1. 先读 `./SKILL.md`
2. 如果你是第一次体验，先看 `./references/quick-mirror-preview.zh-CN.md`
3. 再看 `./references/tier-design.zh-CN.md`
4. 决定是：`预览` / `36` / `108` / `333`
5. 按母 skill 的要求先完成固定前段问题，再进入自适应后段
6. 正式档位跑完后，先进入集中资料吸收和校准
7. 再决定：`先补资料再压实` / `直接导出草稿版 v0` / `继续升档`
8. 最后才生成你自己的 child skill

## 首轮启动应该是什么样

- 如果你在 Codex 里只说：`运行这个技能`
- 理想首轮应该只用 **一条回复** 完成三件事：
  1. 说明这是“先蒸馏、后导出”的母 skill
  2. 说明第一次默认先走 `Quick Mirror / 15 分钟预览`
  3. 直接发第一组问题
- 不应该先连续几轮展示工程后台，例如：
  - “我先读一下 SKILL.md”
  - “我先确认这是不是命令型技能”
  - “我在看脚本和说明文件”

## 这个包里有什么

- 母 `SKILL.md`
- `references/`：包括档位设计与运行期说明
- `references/why-this-is-not-a-diagnosis.zh-CN.md`
- `references/examples/`：公开成功样例
- `assets/question_bank.json`
- `assets/quick_mirror_preview.json`
- `assets/samples/`
- 蒸馏、导出、刷新所需的最小 Python 脚本集合

## 这个包里没有什么

- 没有 QA 打分表
- 没有内部 closeout 文档
- 没有预生成的示例 child skill

## 体验主语

- 请把 `SKILL.md` 视为这套包的主语
- `README-START.zh-CN.md` 只做辅助入口，不替代母 skill

## 重要边界

- 对话环境里能做的是提问、读材料、阶段反馈、校准和导出交接
- 真正运行 Python、生成 `skill.zip`、重新打包 child skill，需要本地脚本或外部工作流
- 这套系统是认知工程工作模型，不是临床诊断，也不是人格真相
- 预览阶段默认不主动索要主资料；正式档位完成后才进入集中资料吸收
- child skill 导出不是终局，后续仍可以继续投喂并走 refresh
"""


def build_codex_live_readme() -> str:
    return """# 已蒸馏运行包入口

这是一个 **蒸馏完成后的 child skill 示例包**，不是第一次使用时的默认入口。

## 它适合谁

- 已经完成蒸馏并拿到自己 child skill 的用户
- 想快速看“最终分身运行包长什么样”的用户

## 它负责什么

- `mirror-chat`
- `decision-review`
- `creative-copilot`
- `ingest-memory`
- `export-handoff`
- 在已有身份基础上的 `refresh`
- 继续投喂新材料并准备下一轮重导出

## 它不负责什么

- 不负责 `Tier selection / 档位选择`
- 不负责首次 build
- 不负责初次蒸馏采集
"""


def build_gpt_readme() -> str:
    return """# GPT Builder 包入口

这个文件夹是给 GPT 会员用户的真实公开下载包。

## 使用顺序

1. 打开 ChatGPT web 的 GPT Builder
2. 把 `./instructions.zh-CN.md` 粘进 Instructions
3. 上传 `./knowledge/` 目录里的文件
4. 参考 `./conversation-starters.zh-CN.md` 填对话启动语
5. 用 `./validation-prompts.zh-CN.md` 做 Preview 测试

## 边界说明

- 这是平台映射包，不是本地构建工具
- 它不会在本地生成 `skill.zip`
- 它也不会运行仓库脚本
"""


def build_chat_readme() -> str:
    return """# 普通对话包入口

这个文件夹是给没有 GPT 会员的用户做轻量镜像体验的公开下载包。

## 使用顺序

1. 先读 `./expectation-note.zh-CN.md`
2. 新开一个空白普通对话
3. 粘贴 `./one-page-prompt.zh-CN.md`
4. 再补 `./quick-intake-template.zh-CN.md`
5. 用 `./validation-prompts.zh-CN.md` 跑固定测试问题

## 边界说明

- 这是轻量入口，不是完整构建工具
- 不支持本地运行仓库脚本
- 不支持自动打包 child skill
"""


def patch_gpt_handoff_for_public(package_dir: Path, has_live_example: bool) -> None:
    handoff = package_dir / "gpt-builder-handoff.json"
    if not handoff.exists():
        return
    payload = json.loads(handoff.read_text(encoding="utf-8"))
    payload["release_role"] = "primary_entry"
    payload["entry_mode"] = "platform_mapping"
    payload["codex_build_package"] = "../codex-build-skill"
    payload["example_child_skill"] = "../examples/codex-live-skill" if has_live_example else "not-bundled-in-this-release"
    handoff.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def copy_item(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def sanitize_public_tree(root: Path) -> None:
    for path in root.rglob("__pycache__"):
        if path.is_dir():
            shutil.rmtree(path)
    for path in root.rglob("*.pyc"):
        if path.is_file():
            path.unlink()


def build_codex_build_skill(skill_root: Path, out_dir: Path) -> Path:
    package_dir = out_dir / "codex-build-skill"
    reset_dir(package_dir)
    items = [
        ("SKILL.md", "SKILL.md"),
        ("requirements.txt", "requirements.txt"),
        ("references", "references"),
        ("assets", "assets"),
        ("scripts", "scripts"),
    ]
    for src_rel, dst_rel in items:
        copy_item(skill_root / src_rel, package_dir / dst_rel)
    sanitize_public_tree(package_dir)
    write_text(package_dir / "README-START.zh-CN.md", build_codex_build_readme())
    return package_dir


def build_codex_live_example(example_child_skill: Path, out_dir: Path) -> Path:
    examples_dir = out_dir / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)
    package_dir = copy_source_child_skill(example_child_skill, examples_dir, target_name="codex-live-skill")
    write_text(package_dir / "README-START.zh-CN.md", build_codex_live_readme())
    return package_dir


def build_gpt_builder_package(codex_live_skill: Path, out_dir: Path, has_live_example: bool) -> Path:
    package_dir = out_dir / "gpt-builder-package"
    reset_dir(package_dir)
    prepare_gpt_builder_handoff(codex_live_skill, package_dir)
    patch_gpt_handoff_for_public(package_dir, has_live_example)
    write_text(package_dir / "README-START.zh-CN.md", build_gpt_readme())
    return package_dir


def build_chat_lite_package(memory: dict[str, Any], kernel: dict[str, Any], matrix: dict[str, Any], out_dir: Path) -> Path:
    package_dir = out_dir / "chat-lite-package"
    reset_dir(package_dir)
    write_text(package_dir / "one-page-prompt.zh-CN.md", build_chat_one_page_prompt(memory, kernel))
    write_text(package_dir / "quick-intake-template.zh-CN.md", build_chat_quick_intake_template())
    write_text(package_dir / "expectation-note.zh-CN.md", build_chat_expectation_note(matrix))
    write_text(package_dir / "validation-prompts.zh-CN.md", build_chat_validation_prompts())
    write_text(package_dir / "README-START.zh-CN.md", build_chat_readme())
    return package_dir


def package_manifest_entry(
    base_dir: Path,
    package_type: str,
    role: str,
    audience: str,
    entry_mode: str,
    directory: Path,
    zip_path: Path,
    *,
    skill_archive_path: Path | None = None,
    dialog_markdown_path: Path | None = None,
) -> dict[str, Any]:
    artifacts: dict[str, Any] = {
        "directory": {
            "path": f"./{directory.relative_to(base_dir).as_posix()}",
            "sha256": sha256_directory(directory),
            "format": "directory",
            "upload_mode": "codex_folder" if package_type == "codex" else "package_folder",
        },
        "zip": {
            "path": f"./{zip_path.relative_to(base_dir).as_posix()}",
            "sha256": sha256_file(zip_path),
            "format": "zip",
            "upload_mode": "zip_download",
        },
    }
    if skill_archive_path is not None:
        artifacts["skill_archive"] = {
            "path": f"./{skill_archive_path.relative_to(base_dir).as_posix()}",
            "sha256": sha256_file(skill_archive_path),
            "format": "skill_archive",
            "upload_mode": "skill_import",
        }
    if dialog_markdown_path is not None:
        artifacts["dialog_markdown"] = {
            "path": f"./{dialog_markdown_path.relative_to(base_dir).as_posix()}",
            "sha256": sha256_file(dialog_markdown_path),
            "format": "dialog_markdown",
            "upload_mode": "dialog_upload",
        }

    return {
        "type": package_type,
        "role": role,
        "audience": audience,
        "entry_mode": entry_mode,
        "directory": artifacts["directory"]["path"],
        "directory_sha256": artifacts["directory"]["sha256"],
        "zip": artifacts["zip"]["path"],
        "zip_sha256": artifacts["zip"]["sha256"],
        "artifacts": artifacts,
    }


def build_release_downloads(
    skill_root: Path,
    out_dir: Path,
    example_child_skill: Path | None = None,
) -> dict[str, Any]:
    skill_root = skill_root.resolve()
    out_dir = out_dir.resolve()
    matrix = load_json(skill_root / "assets" / "channel-capability-matrix.json")
    example_child_skill = example_child_skill.resolve() if example_child_skill else None

    reset_dir(out_dir)

    codex_build_dir = build_codex_build_skill(skill_root, out_dir)

    codex_build_zip = out_dir / CODEX_BUILD_ZIP_NAME
    codex_build_skill_archive = out_dir / CODEX_BUILD_SKILL_ARCHIVE_NAME
    codex_build_dialog = out_dir / CODEX_BUILD_DIALOG_NAME
    zip_directory(codex_build_dir, codex_build_zip)
    zip_directory(codex_build_dir, codex_build_skill_archive)
    write_text(codex_build_dialog, build_codex_build_dialog_markdown(skill_root))

    packages: dict[str, Any] = {
        "codex_build": package_manifest_entry(
            out_dir,
            "codex",
            "primary_entry",
            "first_time_codex_user",
            "first_time_build",
            codex_build_dir,
            codex_build_zip,
            skill_archive_path=codex_build_skill_archive,
            dialog_markdown_path=codex_build_dialog,
        )
    }

    bundle_items: list[Path] = [
        out_dir / "DOWNLOAD-START.zh-CN.md",
        codex_build_dir,
        codex_build_zip,
        codex_build_skill_archive,
        codex_build_dialog,
    ]
    has_live_example = example_child_skill is not None

    if example_child_skill:
        codex_live_dir = build_codex_live_example(example_child_skill, out_dir)
        memory, kernel = load_child_context(codex_live_dir)
        gpt_dir = build_gpt_builder_package(codex_live_dir, out_dir, has_live_example=True)
        chat_dir = build_chat_lite_package(memory, kernel, matrix, out_dir)

        codex_live_zip = out_dir / CODEX_LIVE_EXAMPLE_ZIP_NAME
        codex_live_skill_archive = out_dir / CODEX_LIVE_EXAMPLE_SKILL_ARCHIVE_NAME
        codex_live_dialog = out_dir / CODEX_LIVE_EXAMPLE_DIALOG_NAME
        gpt_zip = out_dir / GPT_ZIP_NAME
        chat_zip = out_dir / CHAT_ZIP_NAME

        zip_directory(codex_live_dir, codex_live_zip)
        zip_directory(codex_live_dir, codex_live_skill_archive)
        write_text(codex_live_dialog, build_codex_live_example_dialog_markdown(codex_live_dir))
        zip_directory(gpt_dir, gpt_zip)
        zip_directory(chat_dir, chat_zip)

        packages["codex_live_example"] = package_manifest_entry(
            out_dir,
            "codex",
            "secondary_example",
            "post_distillation_codex_user",
            "post_distillation_runtime",
            codex_live_dir,
            codex_live_zip,
            skill_archive_path=codex_live_skill_archive,
            dialog_markdown_path=codex_live_dialog,
        )
        packages["gpt_builder"] = package_manifest_entry(
            out_dir,
            "gpt_builder",
            "primary_entry",
            "gpt_member_user",
            "platform_mapping",
            gpt_dir,
            gpt_zip,
        )
        packages["chat"] = package_manifest_entry(
            out_dir,
            "chat",
            "primary_entry",
            "chat_user",
            "chat_lite",
            chat_dir,
            chat_zip,
        )
        bundle_items.extend(
            [
                out_dir / "examples",
                codex_live_zip,
                codex_live_skill_archive,
                codex_live_dialog,
                gpt_dir,
                gpt_zip,
                chat_dir,
                chat_zip,
            ]
        )

    write_text(out_dir / "DOWNLOAD-START.zh-CN.md", build_download_start(has_live_example))

    bundle_zip = out_dir / BUNDLE_ZIP_NAME
    zip_bundle(out_dir, bundle_zip, bundle_items)

    manifest = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "download_start": "./DOWNLOAD-START.zh-CN.md",
        "packages": packages,
        "bundle": {
            "type": "bundle",
            "role": "distribution_bundle",
            "zip": f"./{BUNDLE_ZIP_NAME}",
            "zip_sha256": sha256_file(bundle_zip),
        },
    }
    write_text(out_dir / "release-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill-root", required=True)
    parser.add_argument("--example-child-skill")
    parser.add_argument("--child-skill", help="Legacy alias for --example-child-skill.")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    example_child_skill = args.example_child_skill or args.child_skill
    manifest = build_release_downloads(
        Path(args.skill_root),
        Path(args.out_dir),
        Path(example_child_skill) if example_child_skill else None,
    )
    print(f"[OK] wrote release downloads to {Path(args.out_dir)}")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
