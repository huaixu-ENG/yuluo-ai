# 子 skill 导出设计

## 目标
母 skill 不应在 `build` 结束于报告，而应继续把蒸馏结果封装成一个可安装、可更新、可持续刷新的子 skill，并为后续重新打包准备交接材料。

## 导出链路
1. 生成 `persona_model.json`
2. 生成 `mirror-report.zh-CN.md`
3. 生成 `agent-kernel.json`
4. 生成 `memory-snapshot.json`
5. 生成 `micro-calibration-questions.json`
6. 生成 `launch-sheet.zh-CN.md` 与 `launch-sheet.en.md`
7. 生成 child skill 目录
8. 打包 child `skill.zip`

## 刷新链路
1. 读取现有 child skill 中的 `memory-snapshot.json`、`agent-kernel.json`、`mirror-report.zh-CN.md`
2. 吸收新增材料后的 patch packet
3. 合并 memory / kernel / report 附记
4. 重新生成 launch sheets
5. 重建 child skill 目录
6. 由母 skill 或外部工作流打包新的 `skill.zip`

## 核心设计原则
- 运行期中文优先
- 文件名和 JSON key 使用英文
- 子 skill 必须可持续吸收新材料
- 新材料进入后，先发 3-7 道短校准题，再更新 memory
- 高风险事项始终升级给真人确认
- 截图材料支持，但提醒用户文字版通常更稳

## 导出内容清单
- `SKILL.md`
- `agents/openai.yaml`
- `references/identity-summary.zh-CN.md`
- `references/mirror-report.zh-CN.md`
- `references/memory-snapshot.json`
- `references/agent-kernel.json`
- `references/micro-calibration-questions.json`
- `references/source-ledger.json`
- `references/update-policy.zh-CN.md`
- `references/launch-sheet.zh-CN.md`
- `references/launch-sheet.en.md`
- `assets/README-user.zh-CN.md`
- `assets/README-user.en.md`
