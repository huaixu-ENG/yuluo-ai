#!/usr/bin/env python3
"""Generate a user-facing delivery handoff page for export or refresh outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def manifest_path(manifest: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = manifest.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["export", "refresh"], required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--install-readiness-json", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest = load_json(args.manifest)
    readiness = load_json(args.install_readiness_json)
    out_path = Path(args.out)

    zip_path = manifest_path(manifest, "child_skill_zip", "refreshed_zip")
    child_dir = manifest_path(manifest, "child_skill_dir", "refreshed_child_skill")
    launch_cn = manifest_path(manifest, "launch_cn")
    launch_en = manifest_path(manifest, "launch_en")

    lines: list[str] = []
    lines.append("# 交付页")
    lines.append("")
    lines.append("## 0. 当前交付结论")
    lines.append(f"- 当前模式：`{args.mode}`。")
    lines.append(f"- 已生成包：`{zip_path}`")
    lines.append(f"- 仓库内安装就绪校验：{readiness.get('readiness_status_zh', '未知')}。")
    lines.append("- 这表示仓库已经验证 zip 结构与必需文件，不表示已经在目标平台真实安装成功。")
    lines.append("")

    lines.append("## 1. 你现在拿到了什么")
    lines.append(f"- child skill 目录：`{child_dir}`")
    lines.append(f"- skill.zip：`{zip_path}`")
    lines.append(f"- 中文启动文档：`{launch_cn}`")
    lines.append(f"- 英文启动文档：`{launch_en}`")
    if args.mode == "refresh":
        lines.append(f"- refresh changelog：`{manifest_path(manifest, 'refresh_changelog')}`")
        lines.append(f"- refresh history：`{manifest_path(manifest, 'refresh_history_view')}`")
        lines.append(f"- refresh dimensions：`{manifest_path(manifest, 'refresh_dimensions_md')}`")
    lines.append("")

    lines.append("## 2. 仓库里已经验证了什么")
    for item in readiness.get("checks", []):
        if item.get("ok"):
            lines.append(f"- {item['label']}：{item['detail']}")
    lines.append("")

    lines.append("## 3. 还没有验证什么")
    lines.append("- 还没有在 ChatGPT / Codex / API / Atlas 上逐个平台做真实安装实测。")
    lines.append("- 还没有覆盖平台侧上传、启用、回滚、灰度。")
    lines.append("- 如果目标平台对 zip 根目录或导入方式有额外要求，仍需平台侧再验一次。")
    lines.append("")

    lines.append("## 4. 维护者下一步怎么做")
    lines.append("1. 先保留这次导出的 `skill.zip`、manifest 和启动文档。")
    lines.append("2. 在目标平台尝试导入当前 `skill.zip`。")
    lines.append("3. 如果平台不接受当前 zip 根目录，记录平台要求，不要在仓库里假装“已经安装成功”。")
    if args.mode == "refresh":
        lines.append("4. refresh 后优先一起查看 changelog、history、dimensions，确认这次到底改了什么再决定是否继续 refresh。")
    else:
        lines.append("4. 首次导出后，优先验证用户能否根据启动文档和 user guide 直接开始使用。")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[OK] wrote {out_path}")


if __name__ == "__main__":
    main()
