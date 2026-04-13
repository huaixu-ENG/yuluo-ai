# refresh-avatar 使用说明

## 目标
在已有子分身 skill 基础上，吸收新增材料后，低成本刷新并重新导出，而不是每次都从母 skill 全流程重跑。

这里的“重新导出”指的是由母 skill 或外部工作流重新打包新的分身包；子 skill 本身负责整理最新状态、发短校准题、吸收回答，并为重新导出准备材料。

## 推荐流程
1. 收集新增材料摘要，例如新日记、项目记录、截图材料说明。
2. 让子 skill 先发 3-7 道短校准题。
3. 把新增材料摘要和回答整理成 patch 输入。
4. 使用 `scripts/build_refresh_patch.py` 生成标准 refresh patch。
5. 使用 `scripts/refresh_avatar_bundle.py` 刷新 memory / kernel / report 并重新打包。
6. 查看 `refresh-changelog.zh-CN.md`，确认这次到底改了什么、没改什么、哪里仍然不稳。
7. 查看 `refresh-history.zh-CN.md`，把这次变化放回连续历史里看，而不是只盯单轮 patch。
8. 查看 `refresh-dimensions.zh-CN.md` 与 `refresh-dimensions.json`，确认这轮到底是哪几个维度在动、目前判断层级是什么、下一步还该补什么证据。

## 推荐产物

一次标准 refresh 之后，至少应产出：

- 新的 `memory-snapshot.json`
- 新的 `agent-kernel.json`
- 新的 `mirror-report.zh-CN.md`
- 新的 `launch-sheet.zh-CN.md / launch-sheet.en.md`
- 新的 `child-dist/skill.zip`
- 一份 `refresh-changelog.zh-CN.md`
- 一份 `refresh-history.zh-CN.md`
- 一份 `refresh-dimensions.json`
- 一份 `refresh-dimensions.zh-CN.md`

其中 `refresh-changelog.zh-CN.md` 的作用不是重复 patch，而是回答：

- 为什么触发这次刷新
- 这次明确改了什么
- 哪些核心锚点没有变
- 当前仍然不稳的地方
- 新版本接下来该怎么用

而 `refresh-history.zh-CN.md` 的作用是回答：

- 到目前为止一共 refresh 了几轮
- 最近几轮是在修不同问题，还是反复在修同一片结构
- 现在更像短期波动、持续收敛，还是已经该回母 skill 正式重校准

而 `refresh-dimensions.*` 的作用是回答：

- 本轮重点变化维度是哪几个
- 每个维度当前是“疑似变化 / 待继续观察 / 已进入规则层”中的哪一种
- 这些变化是否已经开始影响实际推进方式
- 下一步每个维度最值得补什么证据

## 什么时候不建议只走 refresh-avatar
- 新增材料太多，已经明显改变核心身份叙事
- 原先不确定区被大面积推翻
- 用户明确说“这已经不是我了”
- 需要重新跑更高档位题库

这种情况下，建议回到母 skill 主流程，再做一轮正式校准。
