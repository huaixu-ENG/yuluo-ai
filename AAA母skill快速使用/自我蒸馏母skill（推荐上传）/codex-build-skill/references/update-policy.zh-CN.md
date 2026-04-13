# 增量更新策略

新增材料后默认执行：
1. 吸收材料
2. 判断哪些维度可能变化
3. 发 3-7 道短校准题
4. 收到回答后更新 memory
5. 提示当前已可准备导出交接材料，并交由母 skill 或外部工作流重新打包

## 材料类型
- 日记
- 长文本自述
- 聊天记录
- 项目记录
- 收藏整理
- 截图与长截图

## 图片策略
- 可收截图，但提醒用户文字版通常更稳
- 若当前环境图像理解弱，优先要求 OCR 文本或摘要
- 永远提醒用户先脱敏第三方信息
- 详细规则见 [screenshot-ingestion.zh-CN.md](screenshot-ingestion.zh-CN.md)

## refresh-avatar 实操
- 若已经有一个导出的子 skill，需要基于新增材料刷新分身，优先使用 `scripts/refresh_avatar_bundle.py`
- 若只是重新打包同一份 memory / kernel / report，则继续使用 `scripts/package_avatar_skill.py`
- 若新增材料较多且导致结构性漂移，建议回到母 skill 主流程再做一轮正式校准
