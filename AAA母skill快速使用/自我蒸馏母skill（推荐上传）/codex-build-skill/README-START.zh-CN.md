# Codex 母 Skill 入口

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
