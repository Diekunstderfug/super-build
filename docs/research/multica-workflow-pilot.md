# Multica 现有工作流的微调建议

**保留项目现有的列、负责人和交接规则。** 在原单写清要交付什么、凭什么判断完成、到哪里停。已有说明足够时直接复用，不加表单、确认轮次或新阶段。

用同一个问题就能看出执行是否偏离目标。

- **“查清导出为什么少一行，先别改代码。”** 给出复现条件、原因和证据就可以交付。发现修法也停在诊断。
- **“修复导出少一行的问题，PR 留给我审。”** 诊断只是中间结果。在原单完成修复和[独立复核](../workflow/software-review-handoff.md)，把 PR、对应提交、复核结论和未验项一起交付。停在审阅点。

沿用[现有任务说明](../../templates/task.md)和[项目工作流](../../skills/multica-collab/references/coordination.md#follow-the-project-workflow)。开工时看用户最新确认的目标。能由原负责人连续完成的工作就留在一起。接手或恢复时对照原单，只补可能改变下一步判断的缺失信息。交付前逐项核对用户要的结果。

只有同一种漏项反复出现，且现有说明和复核都没能解决时，再评估是否值得增加阶段。比较实际漏项、重复派发和用户需要代转的次数，不能靠省掉复核减少交接。

## 社区案例备查

要看哪些做法能在原有步骤里减少执行偏移，见[社区提示词对照与离线演练](multica-prompt-review.md)。

以下为 2026-12-19 核对的公开设计和评审记录。可从 [Lona 的需求评审](https://github.com/duthaho/lona/pull/38#pullrequestreview-6421089267)看如何识别歧义，从 [OpenSpec 示例](https://openspec.dev/docs/quickstart)看如何用具体行为表达预期。现阶段沿用 Super Build 已有方法，无需安装这些工具或迁移看板。

### 一个真实例子，先把“主人”定义清楚

Lona 的一个功能允许用户把链接和笔记发给 Telegram 机器人，保存到个人知识库。需求看起来很简单，只有主人能用。问题在于，已有的机器人允许多个账号访问。

| 在哪里看 | 这一步实际改变了什么 |
| --- | --- |
| [第一轮规格评审](https://github.com/duthaho/lona/pull/38#pullrequestreview-6421089267) | 评审指出“主人”没有唯一的定义。其他获准使用机器人的账号能否读写知识库？主人在群里发消息也算吗？需求退回修改。 |
| [修订后的第 19 条验收条件](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/docs/specs/DUTH-277.md#L76)和[第二轮评审](https://github.com/duthaho/lona/pull/38#pullrequestreview-6421110625) | 只认一个指定账号，只在私聊生效。其他获准账号的消息也不能存入知识库或从中取得回答。主人配置无效时不启用。第二轮评审认可了这些修订。 |
| [按阶段拆分的计划](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/docs/specs/DUTH-277.md#L234-L247)和[首批实现](https://github.com/duthaho/lona/pull/39) | 第一批实现明确引用这条验收条件。代码也经历了[要求修改](https://github.com/duthaho/lona/pull/39#pullrequestreview-6421405257)和[复核修订版](https://github.com/duthaho/lona/pull/39#pullrequestreview-6421460063)。 |

这个例子里，需求方只需要判断“群里发的消息应该进私人知识库吗”。技术团队可以据此设计、实现和验证。**把“需求有没有说清”和“实现有没有做到”分成两次检查**，是这套工作流最值得保留的地方。

### 两套已经写好步骤说明的 Multica 项目

#### Lona Delivery · 看哪些任务需要先澄清

[流程说明](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/docs/multica-team.md#L39-L57)和[完整配置](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L118-L290)列出了 6 个自定义状态和 13 个步骤。下表省略停放、阻塞、取消和例外规则。点开各段能直接看到原始 `instructions`。

| 原始路径 | 什么时候走 |
| --- | --- |
| [`todo → in_progress`](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L179-L188) | 小而明确的工作可以直接开始，跳过前面的规格编写和计划批准。 |
| [`todo → spec → spec_review → plan → in_progress`](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L189-L218) | 验收条件含糊、跨多个仓库或影响公共接口等情况，先定义需求。规格有问题就退回。规格质量由评审判断，是否按计划开始由需求方决定。 |
| [`in_progress → code_review → security_review → qa → in_review → done`](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L219-L268) | 代码变更的常规路线。代码评审、安全评审、按验收条件试用和人验收分开。修复后检查新版本。 |
| [`in_progress → in_review`](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L219-L228) | 没有代码产出且未关联 PR 的研究、配置或文档任务，可以提交结果和验证证据，跳过代码专用步骤。 |

**成熟度与接入成本。** [作者公开的配置核对](https://github.com/duthaho/lona/pull/28)记录了当时线上 13 步与清单一致。上面的需求和开发评审另有实际记录。这些证据限于该项目。整份配置包含团队、技能和角色名，[上游脚本](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/scripts/multica_team.py#L201-L231)负责把角色名换成工作区 ID。不能把整个文件直接当成 Multica 的步骤数组导入。原例中合并和上线的安排也不会授予 Super Build 相同权限。

#### Change · 看 AI 进入每一列究竟读什么

[流程图](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/README.md#the-change-workflow)和[步骤配置](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/config.json#L77-L232)对应 [v2.5.0](https://github.com/miran248/multica-workspace/releases/tag/v2.5.0)。一张工单贯穿始终，每列有独立文件。最值得对照读的是下面三对。

| 原始步骤说明 | 两步分别解决什么 |
| --- | --- |
| [triage](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/triage.md) 和 [spec](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/spec.md) | 先查重、判断是否需要设计。进入规格阶段后逐轮确认尚未决定的问题。只要讨论结论的任务可以在确认后结束。 |
| [plan](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/plan.md) 和 [implement](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/implement.md) | 前者把已确认的决定写成范围、排除项、步骤和检查方法。后者才在指定分支实现。 |
| [review](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/review.md) 和 [verify](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/columns/verify.md) | 前者独立检查改动和遗漏。后者在隔离环境对指定版本实际执行计划中的检查，留下版本号和结果。是否进入验证还取决于风险、部署和验证设置。 |

[上游实现](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/README.md#L28-L45)有额外的路由程序、唤醒规则和[运行环境要求](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/README.md#L144-L158)。有[版本和测试记录](https://github.com/miran248/multica-workspace/pull/268)，仍需维护这套配套工具。适合读每列的原文，整套接入成本高于在界面里选择模板。

### 需要补充示例时看哪里

| 需求 | 现成入口 | 使用边界 |
| --- | --- | --- |
| 想直接在 Multica 里选一个模板 | [设置 → 工作流 → 研发交付](https://multica.ai/docs/zh/workflows) | 0.17.0 提供[开发、审核、QA 的列顺序](https://github.com/multica-ai/multica/blob/v0.17.0/packages/views/workflows/templates.ts#L9-L20)。[编辑器初始化时交接配置为空](https://github.com/multica-ai/multica/blob/v0.17.0/packages/views/workflows/workflow-editor-page.tsx#L239-L256)，需要另选处理人和步骤说明。 |
| 想用自然语言和 AI 对齐一个功能 | [OpenSpec 官方五步示例](https://openspec.dev/docs/quickstart) · [2.4.1](https://github.com/Fission-AI/OpenSpec/releases/tag/v2.4.1) | 探索 → 提案 → 你修订计划 → 实现 → 归档。需求明确可直接提案。优先看 `specs/` 中的行为场景。[提案说明](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/src/core/templates/workflows/propose.ts#L24-L37)明确要求停在计划。[验证报告](https://github.com/Fission-AI/OpenSpec/blob/288182470c89874d098609396b98ce129ff4d4ab/src/core/templates/workflows/verify-change.ts#L58-L68)仅供参考，保留独立评审。 |
| 想逐步读中文说明 | [GitHub Spec Kit 中文流程](https://github.com/github/spec-kit/blob/76b80b5f439b7413978c2b28c752a09f92918b3e/README.zh-CN.md#L103-L125) · [1.5.1](https://github.com/github/spec-kit/releases/tag/v1.5.1) | 项目先定准则，再按功能写规格、方案、任务、实现，最后对照差距反复修订。它和 OpenSpec 是两种可选的开发方法，都不直接生成 Multica 看板。 |
| 已有 Multica 小队，想看中文协作范本 | [it235 轻量开发流程](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/squad/software-development/README.md#L21-L44) | [安装说明](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/README.md#L315-L320)把模板放进小队指令。Super Build [已经参考过它](../design.md#reusable-agents-selectable-loops)，不必再装一遍。 |
