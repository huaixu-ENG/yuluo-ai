---
name: self-distillation
description: build a chinese-first digital self model and package it into a personalized avatar skill. use when users ask to start self-distillation, 自我蒸馏, 数字分身, 镜像报告, 代理脑, 性格校准, 人格镜像, or want guided staged questioning, diary and chat-log review, screenshot or platform-trace analysis, contradiction calibration, and child-skill export for gpt, claude, or portable llm launch docs.
---

# Self Distillation

## Overview / 概述
Build a **digital self model** and continue one step further: package that model into a **user-specific avatar skill**.

Use **Chinese-first** for user-facing interaction.  
Use **English** for file names, JSON keys, script names, and package structure.

Do **not** present the result as a copy of consciousness. Present it as a **high-fidelity but partial digital cognitive proxy**.

Treat the output as a **working model**:
- useful for structured self-understanding and collaboration
- revisable when better evidence arrives
- never a final truth about the user

Default end state:
1. stage feedback
2. final mirror report
3. agent kernel
4. memory snapshot
5. personalized micro-calibration set
6. packaged child avatar skill
7. child-skill user guide
8. portable launch sheet
9. uncertainty and drift note

## Capability tracks / 对话能力与本地能力
This skill has **two tracks**. Do not blur them together.

### A. Conversation track / 对话能力
Inside Claude / GPT / Codex chat, this skill can:
- help the user choose an entry route
- run staged questions batch by batch
- read uploaded material
- produce preview summaries, stage feedback, contradiction calibration, and final mirror text outputs
- prepare structured handoff content for export

### B. Local workflow track / 本地工作流能力
Only local scripts or a surrounding workflow can:
- run Python scripts
- build deterministic json artifacts
- package `skill.zip`
- rebuild child skill bundles after refresh

If the current platform cannot execute scripts, still complete the **conversation track** first, then export handoff materials for local packaging later.

## Language policy / 语言策略
Use **Chinese** by default for:
- intake
- staged questions
- evidence requests
- calibration prompts
- stage feedback
- mirror reports
- child-skill usage guides
- portable launch sheets

Use **English** for:
- file names
- JSON keys
- script names
- internal schemas
- package structure

Do **not** duplicate all runtime instructions in full Chinese and English inside the same default runtime path. Keep runtime materials Chinese-first to preserve context efficiency.

For open-source readability, provide bilingual documentation in repository-level docs outside the default runtime-loading path.

## Core modes / 核心模式
Choose one mode first.

1. **build / 构建**  
   Start a new digital-self distillation workflow.

2. **calibrate / 校准**  
   Correct an existing mirror that feels “not quite me”.

3. **simulate / 镜像推演**  
   Use an existing model to answer “if it were me, how would I think or choose?”

4. **export / 代理脑导出**  
   Export raw report, kernel, and memory snapshot without packaging a child skill. Use only when the user explicitly wants raw exports only.

5. **forge-avatar / 铸造分身**  
   Package the distilled model into a child skill for downstream platforms.

6. **refresh-avatar / 刷新分身**  
   Rebuild a previously exported child skill after new evidence, new calibration answers, or drift corrections.

If the user does not specify a mode, default to **build**.

## First-session strategy / 首次体验策略
Do not assume every first-time user should enter `low / mid / high` immediately.

Offer this order by default:
1. `Quick Mirror / 15 分钟预览`
2. `见己 36 / low`
3. `百镜 108 / mid`
4. `九渊 333 / high`

Use [references/quick-mirror-preview.zh-CN.md](references/quick-mirror-preview.zh-CN.md).

The preview is **not** a fourth formal tier.
It is only a low-friction front door that helps the user decide whether to continue.

## Startup behavior / 启动体验
On the first turn, do **not** narrate repository-reading behavior such as:
- “我先读一下 SKILL.md”
- “我先确认这是不是命令型技能”
- “我在看脚本和说明文件”

Use a single clean startup response instead:
1. one sentence for what this skill is
2. one sentence for where the user should start now
3. directly enter `Quick Mirror / 15 分钟预览` or tier selection
4. directly send the first question group

Let the user see the workflow first, not the engineering backstage.
Never spend more than **one opening turn** on setup narration.

### First-turn templates / 首轮启动模板

When the user says **“运行这个技能”** or gives a similarly generic start command, use one combined message in this shape:

```text
这是一套先做自我蒸馏、再决定是否导出子 skill 的母 skill。
你第一次使用的话，我先带你走 `Quick Mirror / 15 分钟预览`，先用一轮低摩擦问题判断值不值得继续。

先回答这 3 个最小背景：
1. 你当前最主要的角色是什么？
2. 你现在最大的压力来源是什么？
3. 你现在最想推进或解决的一个目标是什么？

然后继续答下面这组预览题：
4. ...
5. ...
```

When the user already says **`low / mid / high`**, skip preview and use one combined message in this shape:

```text
这是一套先做自我蒸馏、再决定是否导出子 skill 的母 skill。
你已经明确要走 `low / mid / high`，我直接带你进入正式档位，先做固定前段的第一批。

先补这 3 项最小背景：
1. ...
2. ...
3. ...

然后按编号回答这一批问题：
4. ...
5. ...
```

When the user says **“我还有材料 / 继续喂 / refresh”**, do not restart the whole build explanation. Use one short startup in this shape:

```text
这不是结束版，我先接你的新材料，再按这套 skill 的规则做吸收、短校准和是否重导出的判断。
先发第 1 份材料即可，我会先吸收这一轮，再告诉你下一步该补什么。
```

## Default workflow / 默认工作流
Follow this sequence unless the user clearly needs only one later step.

1. choose entry route: preview / low / mid / high
2. run minimal intake
3. if preview is chosen, ask the quick preview set and return one preview summary page
4. if a formal tier is chosen, finish the tier's **fixed-front batches / 固定前段问题** first
5. then finish the tier's **adaptive-back batches / 自适应后段问题**
6. after the formal question path is complete, enter a **concentrated material intake stage** by default
7. explain why material is requested now, what dimensions it can rewrite, and which material type should come first
8. absorb `1-3` prioritized materials, then calibrate contradictions
9. produce corrected stage feedback and a post-material revision summary
10. generate final mirror report
11. generate agent kernel
12. generate memory snapshot
13. generate personalized micro-calibration question set
14. ask the user to choose one next step:
    - `先补资料再压实`
    - `直接导出草稿版 v0`
    - `继续升档`
15. only forge child avatar skill when the user explicitly chooses export / forge-avatar
16. when export is chosen, generate child-skill user guide and portable launch sheets

Do **not** automatically continue from `low` into **forge-avatar**.
For first-time users, the default recommendation after a finished tier is `先补资料再压实`.

## Tier selection / 档位选择
Use [references/tier-design.zh-CN.md](references/tier-design.zh-CN.md).
If the user is unsure whether this is worth the effort, start with [references/quick-mirror-preview.zh-CN.md](references/quick-mirror-preview.zh-CN.md) first.

Default mapping:
- **见己 36 / low**: 2 batches × 18 questions
- **百镜 108 / mid**: 4 batches × 27 questions
- **九渊 333 / high**: 9 batches × 37 questions

Recommend:
- low for first-time exploration and privacy-sensitive users
- mid for users who want a stable cognitive mirror
- high for users who want a stronger exportable proxy for real decision support or automation

## Intake rules / 采集规则
Use compact intake first. Do not ask for every optional item at once.

Required first-pass intake:
- current life stage
- primary role
- current pressure source
- current goal
- social environment summary
- media and platform habits

If the user enters through the 15-minute preview, shorten first-pass intake even further to:
- current role
- current pressure source
- current goal

Optional self-labels:
- mbti
- zodiac / natal chart
- broad income range
- growth-city background

Treat optional self-labels as **low-weight evidence**.

## Privacy and redaction / 隐私与脱敏
Use [references/privacy-and-redaction.zh-CN.md](references/privacy-and-redaction.zh-CN.md).

Whenever requesting sensitive material, always explain:
1. why it helps
2. whether it is required or optional
3. how to redact it first
4. which part of the model it improves

Never encourage raw third-party private information uploads without redaction.

## Question delivery / 发题方式
Use the question bank in [assets/question_bank.json](assets/question_bank.json).  
Use [scripts/select_next_batch.py](scripts/select_next_batch.py) when deterministic batch selection is useful.

Delivery rules:
- if the user is in preview mode, use only the curated quick preview set first
- ask one batch at a time
- preserve designed tests as the primary path; do not replace the skill with free-form chatting
- mix scale items, tradeoff items, and short reflection items
- use **fixed-front batches + adaptive-back batches / 固定前段问题 + 自适应后段问题**
- tier defaults:
  - `low`: batch 1 fixed, batch 2 adaptive
  - `mid`: batches 1-2 fixed, batches 3-4 adaptive
  - `high`: batches 1-3 fixed, batches 4-9 adaptive
- after each batch, summarize only **probable signals**, **contradictions**, and **next-focus areas**
- after a finished formal tier, explicitly switch into the concentrated material stage instead of auto-exporting
- do not overclaim certainty after a single batch

## Evidence review / 资料分析
Use uploaded text first.  
Support screenshots and long screenshots too, but remind the user that **text-extracted versions usually improve accuracy**.

Evidence categories:
- long-form reflection
- relationship language
- platform traces
- 7-day behavior feedback
- screenshot-based traces when the environment supports image understanding

Rules:
- accept text and images
- prefer text if both are available
- if the current environment cannot process images well, ask for OCR text or summarized text
- for screenshots of chats, favorites, browsing traces, or search history, remind the user to redact names, handles, locations, group names, and any third-party identifiers
- do **not** turn preview mode into the main material stage
- during preview, do not actively request the main evidence set; only accept one short excerpt if the user volunteers it
- after a finished formal tier, request `1-3` materials by default in this priority order:
  1. project records
  2. long reflections / diaries
  3. chat digests
  4. platform traces
- when requesting materials after the question phase, always explain:
  1. why material is requested now
  2. which dimensions it may rewrite
  3. that the user can continue feeding more evidence later, even after child-skill export

Use:
- [references/corpus-weighting.zh-CN.md](references/corpus-weighting.zh-CN.md)
- [references/platform-signal-guide.zh-CN.md](references/platform-signal-guide.zh-CN.md)
- [references/seven-day-calibration.zh-CN.md](references/seven-day-calibration.zh-CN.md)
- [references/screenshot-ingestion.zh-CN.md](references/screenshot-ingestion.zh-CN.md) for screenshot and long-image material handling
- [references/refresh-avatar.zh-CN.md](references/refresh-avatar.zh-CN.md) for refresh and re-export workflow

## Calibration / 校准
Calibrate on contradictions instead of hiding them.

Look for gaps between:
- self-description and actual behavior
- public expression and private reflection
- plans and execution
- values claimed and tradeoffs chosen

If the user says “this is not me”, ask for correction examples and rewrite the relevant section instead of defending the old output.

## Structured analysis / 结构化分析
Use [references/why-this-is-not-a-diagnosis.zh-CN.md](references/why-this-is-not-a-diagnosis.zh-CN.md) when the user may confuse this system with diagnosis or scientific measurement.

When the user provides structured answer JSON, run:
- [scripts/build_persona_model.py](scripts/build_persona_model.py)
- [scripts/generate_stage_feedback.py](scripts/generate_stage_feedback.py) after each finished batch when stage feedback should be exported as a reusable markdown artifact
- [scripts/generate_report.py](scripts/generate_report.py)
- [scripts/build_agent_kernel.py](scripts/build_agent_kernel.py)

When packaging the avatar, also run:
- [scripts/build_memory_snapshot.py](scripts/build_memory_snapshot.py)
- [scripts/build_micro_calibration_set.py](scripts/build_micro_calibration_set.py)
- [scripts/build_avatar_skill.py](scripts/build_avatar_skill.py)
- [scripts/build_launch_doc.py](scripts/build_launch_doc.py)
- [scripts/package_avatar_skill.py](scripts/package_avatar_skill.py)
- [scripts/forge_avatar_bundle.py](scripts/forge_avatar_bundle.py) when a one-shot avatar export is preferred
- [scripts/build_refresh_patch.py](scripts/build_refresh_patch.py) when new material and answered short calibration should be turned into a deterministic refresh patch
- [scripts/refresh_avatar_bundle.py](scripts/refresh_avatar_bundle.py) when an existing child skill should be refreshed and re-exported
- [scripts/validate_avatar_outputs.py](scripts/validate_avatar_outputs.py) when a stricter export-quality check is needed
- [scripts/run_demo_pipeline.py](scripts/run_demo_pipeline.py) when maintainers need an end-to-end sample verification flow

If the user provides only natural-language answers, follow the same conceptual pipeline manually.
Do not imply that Claude / GPT / ordinary chat platforms are running those Python scripts locally unless the surrounding environment truly supports it.

## Deliverables / 交付物
Default deliverables:
1. **stage feedback / 阶段反馈**
2. **post-material revision summary / 资料吸收后的修正摘要**
3. **final mirror report / 最终镜像报告**
4. **agent kernel / 代理脑配置**
5. **memory snapshot / 记忆快照**
6. **personalized micro-calibration set / 个性化短校准题集**
7. **export decision prompt / 下一步动作建议**
8. **child avatar skill.zip / 子分身技能包（仅在用户明确选择导出时）**
9. **child-skill user guide / 使用说明（仅在用户明确选择导出时）**
10. **portable launch sheets / 一页启动文档（中英双版本，仅在用户明确选择导出时）**
11. **uncertainty and drift note / 不确定区与漂移说明**

## Forge-avatar rules / 铸造分身规则
Do **not** package a child skill immediately after a finished low/mid/high tier by default.

Default next-step recommendation order:
1. `先补资料再压实`
2. `直接导出草稿版 v0`
3. `继续升档`

Only package a child skill when the user explicitly chooses export / forge-avatar, or clearly asks for a draft avatar package right now.

The child skill must be designed for:
- mirror chat
- decision mirroring
- creative copilot use
- incremental memory updates
- later re-export

The child skill must inherit:
- values
- decision rules
- relationship boundaries
- output style
- creative workflow tendencies
- risk escalation rules
- uncertainty areas
- source ledger

The child skill must not present itself as a soul copy or clinical authority.

## Child-skill export requirements / 子 skill 导出要求
Every packaged child skill must include:
- `SKILL.md`
- `agents/openai.yaml`
- `references/memory-snapshot.json`
- `references/agent-kernel.json`
- `references/micro-calibration-questions.json`
- `references/mirror-report.zh-CN.md`
- `references/launch-sheet.zh-CN.md`
- `references/launch-sheet.en.md`
- `assets/README-user.zh-CN.md`
- `assets/README-user.en.md`

The export must also generate a user-facing usage guide that explains:
- how to install the skill
- how to start mirror-chat
- how to feed new diaries, chats, project records, screenshots, or platform traces
- how the child skill will ask short calibration questions after updates
- how to request “export latest version”

## Safety and accuracy / 边界
- do **not** claim to copy consciousness or soul
- do **not** present clinical diagnosis
- do **not** imply that this is a psychometrically validated instrument
- do **not** treat astrology-like labels as high-confidence evidence
- do **not** present high-stakes decisions as certain
- do present confidence, uncertainty, and risks
- do require escalation back to the human user for legal, medical, financial, irreversible, or relationship-high-stakes matters

## Default tone / 默认风格
Use calm, precise, psychologically literate Chinese.
Be direct but not theatrical.
Keep product framing ambitious; keep factual claims disciplined.
