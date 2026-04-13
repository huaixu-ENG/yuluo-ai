#!/usr/bin/env python3
"""Validate packaged skill.zip for repository-side install readiness."""

from __future__ import annotations

import argparse
import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from package_avatar_skill import MAX_SIZE_BYTES, REQUIRED_FILES


def ensure(cond: bool, message: str) -> None:
    if not cond:
        raise SystemExit(message)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_markdown(payload: dict[str, Any], out_path: Path) -> None:
    lines: list[str] = []
    lines.append("# Install Readiness")
    lines.append("")
    lines.append("## 0. 结论")
    lines.append(f"- 仓库内安装就绪校验：{payload['readiness_status_zh']}。")
    lines.append(f"- zip 根目录：`{payload['zip_root']}`。")
    lines.append(f"- zip 体积：{payload['zip_size_bytes']} bytes。")
    products = "、".join(payload.get("declared_products", [])) or "未声明"
    lines.append(f"- `agents/openai.yaml` 声明产品：{products}。")
    lines.append("")
    lines.append("## 1. 仓库内已验证")
    lines.append("- zip 可以被正常打开和解包。")
    lines.append("- zip 内只包含一个根目录，并保留完整 child skill 结构。")
    lines.append("- 必需文件已经全部出现在 zip 内。")
    lines.append("- `agents/openai.yaml` 中的产品声明已存在。")
    lines.append("")
    lines.append("## 2. 当前没有验证")
    lines.append("- 这不等于已经在 ChatGPT / Codex / API / Atlas 上真实安装成功。")
    lines.append("- 这一步没有覆盖平台侧上传、启用、灰度、回滚。")
    lines.append("- 如果目标平台对 zip 根目录有额外要求，仍需做平台实测。")
    lines.append("")
    lines.append("## 3. 关键检查")
    for item in payload.get("checks", []):
        status = "OK" if item.get("ok") else "FAIL"
        lines.append(f"- {status} {item['label']}：{item['detail']}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip-path", required=True)
    parser.add_argument("--child-skill-dir", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    args = parser.parse_args()

    zip_path = Path(args.zip_path)
    child_skill_dir = Path(args.child_skill_dir)
    ensure(zip_path.exists(), f"zip not found: {zip_path}")
    ensure(child_skill_dir.exists(), f"child skill dir not found: {child_skill_dir}")

    zip_size = zip_path.stat().st_size
    ensure(zip_size <= MAX_SIZE_BYTES, f"zip too large: {zip_size} > {MAX_SIZE_BYTES}")

    with zipfile.ZipFile(zip_path) as zf:
        members = [name for name in zf.namelist() if name and not name.endswith("/")]
        ensure(members, "zip has no files")
        roots = sorted({name.split("/", 1)[0] for name in members})
        ensure(len(roots) == 1, f"zip must contain exactly one root directory, got: {roots}")
        zip_root = roots[0]
        required_in_zip = [f"{zip_root}/{rel}" for rel in REQUIRED_FILES]
        missing_in_zip = [rel for rel in required_in_zip if rel not in members]
        ensure(not missing_in_zip, "zip missing required files:\n- " + "\n- ".join(missing_in_zip))

        with tempfile.TemporaryDirectory() as temp_dir:
            extract_root = Path(temp_dir)
            zf.extractall(extract_root)
            extracted_skill = extract_root / zip_root
            ensure(extracted_skill.exists(), f"extracted root missing: {extracted_skill}")
            openai_yaml = extracted_skill / "agents/openai.yaml"
            ensure(openai_yaml.exists(), "zip missing agents/openai.yaml after extraction")
            openai_text = openai_yaml.read_text(encoding="utf-8")

    child_name = child_skill_dir.name
    declared_products: list[str] = []
    for line in openai_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            declared_products.append(stripped[2:].strip())

    checks = [
        {"label": "zip 可打开", "ok": True, "detail": "zip 文件可被正常读取"},
        {"label": "单一根目录", "ok": True, "detail": f"zip 根目录为 {zip_root}"},
        {"label": "必需文件齐全", "ok": True, "detail": f"共校验 {len(REQUIRED_FILES)} 个必需文件"},
        {"label": "产品声明存在", "ok": bool(declared_products), "detail": "、".join(declared_products) or "未找到"},
        {"label": "根目录与 child-skill 名称一致", "ok": zip_root == child_name, "detail": f"{zip_root} vs {child_name}"},
    ]

    payload = {
        "zip_path": str(zip_path.resolve()),
        "child_skill_dir": str(child_skill_dir.resolve()),
        "zip_root": zip_root,
        "zip_size_bytes": zip_size,
        "declared_products": declared_products,
        "readiness_status": "validated" if all(item["ok"] for item in checks) else "warning",
        "readiness_status_zh": "已验证" if all(item["ok"] for item in checks) else "存在警告",
        "checks": checks,
        "validated_scope": [
            "zip can be opened and extracted",
            "single root directory preserved",
            "required files are present inside zip",
            "product declarations exist in agents/openai.yaml",
        ],
        "not_validated_scope": [
            "real installation on target platform",
            "platform-specific upload flow",
            "online release, rollback, or distribution policy",
        ],
    }

    write_json(Path(args.out_json), payload)
    build_markdown(payload, Path(args.out_md))
    print(f"[OK] wrote {args.out_json}")
    print(f"[OK] wrote {args.out_md}")


if __name__ == "__main__":
    main()
