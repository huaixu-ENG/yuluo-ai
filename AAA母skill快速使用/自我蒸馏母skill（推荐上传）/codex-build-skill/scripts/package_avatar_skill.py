#!/usr/bin/env python3
"""Validate and package the generated child avatar skill into skill.zip."""

from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

REQUIRED_FILES = [
    'SKILL.md',
    'agents/openai.yaml',
    'references/identity-summary.zh-CN.md',
    'references/mirror-report.zh-CN.md',
    'references/memory-snapshot.json',
    'references/agent-kernel.json',
    'references/micro-calibration-questions.json',
    'references/source-ledger.json',
    'references/update-policy.zh-CN.md',
    'references/launch-sheet.zh-CN.md',
    'references/launch-sheet.en.md',
    'assets/README-user.zh-CN.md',
    'assets/README-user.en.md',
]

MAX_SIZE_BYTES = 15 * 1024 * 1024


def validate(skill_dir: Path) -> None:
    missing = [rel for rel in REQUIRED_FILES if not (skill_dir / rel).exists()]
    if missing:
        raise SystemExit('Missing required child-skill files:\n- ' + '\n- '.join(missing))


def package(skill_dir: Path, out_zip: Path) -> None:
    with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(skill_dir.rglob('*')):
            if path.is_file():
                zf.write(path, path.relative_to(skill_dir.parent))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--skill-dir', required=True)
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_zip = out_dir / 'skill.zip'

    validate(skill_dir)
    package(skill_dir, out_zip)
    size = out_zip.stat().st_size
    if size > MAX_SIZE_BYTES:
        raise SystemExit(f'Packaged child skill is too large: {size} bytes > {MAX_SIZE_BYTES} bytes')
    print(f'[OK] wrote {out_zip} ({size} bytes)')


if __name__ == '__main__':
    main()
