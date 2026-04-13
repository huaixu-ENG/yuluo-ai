#!/usr/bin/env python3
"""One-shot avatar export pipeline."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from build_avatar_skill import build_avatar_skill


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--workdir', required=True)
    parser.add_argument('--skill-root', required=True)
    parser.add_argument('--persona', required=True)
    parser.add_argument('--question-bank', required=True)
    parser.add_argument('--display-name', default='数字分身')
    parser.add_argument('--report')
    parser.add_argument('--kernel')
    parser.add_argument('--memory')
    parser.add_argument('--micro')
    args = parser.parse_args()

    workdir = Path(args.workdir)
    skill_root = Path(args.skill_root)
    scripts = skill_root / 'scripts'
    workdir.mkdir(parents=True, exist_ok=True)

    report = Path(args.report) if args.report else workdir / 'mirror-report.zh-CN.md'
    kernel = Path(args.kernel) if args.kernel else workdir / 'agent-kernel.json'
    memory = Path(args.memory) if args.memory else workdir / 'memory-snapshot.json'
    micro = Path(args.micro) if args.micro else workdir / 'micro-calibration-questions.json'
    launch_cn = workdir / 'launch-sheet.zh-CN.md'
    launch_en = workdir / 'launch-sheet.en.md'
    child_dir = workdir / 'child-skill'
    child_dist = workdir / 'child-dist'
    user_guide_zh = workdir / 'README-user.zh-CN.md'
    user_guide_en = workdir / 'README-user.en.md'
    manifest = workdir / 'export-manifest.json'
    install_readiness_json = workdir / 'install-readiness.json'
    install_readiness_md = workdir / 'install-readiness.zh-CN.md'
    delivery_handoff = workdir / 'delivery-handoff.zh-CN.md'

    run([sys.executable, str(scripts / 'validate_question_bank.py'), '--question-bank', args.question_bank])

    if not report.exists():
        run([sys.executable, str(scripts / 'generate_report.py'), '--persona', args.persona, '--out', str(report)])
    if not kernel.exists():
        run([sys.executable, str(scripts / 'build_agent_kernel.py'), '--persona', args.persona, '--out', str(kernel)])
    if not memory.exists():
        run([sys.executable, str(scripts / 'build_memory_snapshot.py'), '--persona', args.persona, '--report', str(report), '--out', str(memory)])
    if not micro.exists():
        run([sys.executable, str(scripts / 'build_micro_calibration_set.py'), '--persona', args.persona, '--question-bank', args.question_bank, '--out', str(micro)])

    run([sys.executable, str(scripts / 'build_launch_doc.py'), '--memory', str(memory), '--kernel', str(kernel), '--out-cn', str(launch_cn), '--out-en', str(launch_en)])
    build_avatar_skill(memory, kernel, report, micro, launch_cn, launch_en, child_dir, display_name=args.display_name)
    run([sys.executable, str(scripts / 'package_avatar_skill.py'), '--skill-dir', str(child_dir), '--out-dir', str(child_dist)])

    user_guide_zh.write_text((child_dir / 'assets/README-user.zh-CN.md').read_text(encoding='utf-8'), encoding='utf-8')
    user_guide_en.write_text((child_dir / 'assets/README-user.en.md').read_text(encoding='utf-8'), encoding='utf-8')
    manifest.write_text(json.dumps({
        'display_name': args.display_name,
        'persona': str(Path(args.persona).resolve()),
        'report': str(report.resolve()),
        'kernel': str(kernel.resolve()),
        'memory': str(memory.resolve()),
        'micro': str(micro.resolve()),
        'launch_cn': str(launch_cn.resolve()),
        'launch_en': str(launch_en.resolve()),
        'child_skill_dir': str(child_dir.resolve()),
        'child_skill_zip': str((child_dist / 'skill.zip').resolve()),
        'user_guide_zh': str(user_guide_zh.resolve()),
        'user_guide_en': str(user_guide_en.resolve()),
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    run([
        sys.executable,
        str(scripts / 'validate_skill_zip_install.py'),
        '--zip-path', str(child_dist / 'skill.zip'),
        '--child-skill-dir', str(child_dir),
        '--out-json', str(install_readiness_json),
        '--out-md', str(install_readiness_md),
    ])
    manifest.write_text(json.dumps({
        'display_name': args.display_name,
        'persona': str(Path(args.persona).resolve()),
        'report': str(report.resolve()),
        'kernel': str(kernel.resolve()),
        'memory': str(memory.resolve()),
        'micro': str(micro.resolve()),
        'launch_cn': str(launch_cn.resolve()),
        'launch_en': str(launch_en.resolve()),
        'child_skill_dir': str(child_dir.resolve()),
        'child_skill_zip': str((child_dist / 'skill.zip').resolve()),
        'user_guide_zh': str(user_guide_zh.resolve()),
        'user_guide_en': str(user_guide_en.resolve()),
        'install_readiness_json': str(install_readiness_json.resolve()),
        'install_readiness_md': str(install_readiness_md.resolve()),
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    run([
        sys.executable,
        str(scripts / 'generate_delivery_handoff.py'),
        '--mode', 'export',
        '--manifest', str(manifest),
        '--install-readiness-json', str(install_readiness_json),
        '--out', str(delivery_handoff),
    ])
    manifest.write_text(json.dumps({
        'display_name': args.display_name,
        'persona': str(Path(args.persona).resolve()),
        'report': str(report.resolve()),
        'kernel': str(kernel.resolve()),
        'memory': str(memory.resolve()),
        'micro': str(micro.resolve()),
        'launch_cn': str(launch_cn.resolve()),
        'launch_en': str(launch_en.resolve()),
        'child_skill_dir': str(child_dir.resolve()),
        'child_skill_zip': str((child_dist / 'skill.zip').resolve()),
        'user_guide_zh': str(user_guide_zh.resolve()),
        'user_guide_en': str(user_guide_en.resolve()),
        'install_readiness_json': str(install_readiness_json.resolve()),
        'install_readiness_md': str(install_readiness_md.resolve()),
        'delivery_handoff': str(delivery_handoff.resolve()),
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    run([
        sys.executable,
        str(scripts / 'validate_avatar_outputs.py'),
        '--child-skill', str(child_dir),
        '--launch-cn', str(launch_cn),
        '--launch-en', str(launch_en),
        '--export-manifest', str(manifest),
    ])

    print('[OK] forge complete')
    print(f'report={report}')
    print(f'kernel={kernel}')
    print(f'memory={memory}')
    print(f'micro={micro}')
    print(f'launch_cn={launch_cn}')
    print(f'launch_en={launch_en}')
    print(f'child_skill_dir={child_dir}')
    print(f'child_skill_zip={child_dist / "skill.zip"}')
    print(f'manifest={manifest}')


if __name__ == '__main__':
    main()
