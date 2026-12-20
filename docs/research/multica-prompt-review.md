# Multica 社区提示词对照

**采纳进展（2026-12-20）。** [测试与代码评审工程师](../../agents/test-code-review-engineer.md#workflow-and-boundaries)已采纳第 2、3 项，要求核对额外行为的依据，并按版本和条件报告失败次数与总次数。[`frame-problem`](../../skills/frame-problem/SKILL.md#explore-and-specify-requirements)也已要求写明需要保留的行为和指标。第 1 项仍是建议，即复用旧工单时说明哪些条件沿用、变更或失效。

## 2026-12-19 原始提案

**最值得借用的是三个具体判断。** 复用旧需求时哪些条件还算数，复核改动时有没有多做，测试结果反复时如何报告。都可以由原负责人在已有步骤里完成。以下是当时的建议措辞。

2026-12-19 对照公开的 Multica 角色、小队、步骤说明和关联技能，以及 Super Build 当时的工作树。外部链接指向核对过的版本。公开配置能说明作者希望 Agent 做什么，各工作区是否实际启用、运行效果如何要另验。

## 优先考虑的三处微调

### 1. 引用旧工单时，划清沿用范围

[it235 的上游引用指南](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/skills/platform/multica-platform-jira/references/upstream-read.md#L46-L69)区分从旧单继承的条件、本次新增的条件和只作背景的历史材料。我们已有[要求来源和状态](../../skills/frame-problem/SKILL.md#L16-L24)、[旧证据适用性检查](../../skills/team-memory/SKILL.md#L10-L16)。有用的补充是告诉接手者哪些旧条件已经不适用。

> 复用旧任务且容易混淆范围时，只说明影响这次判断的沿用项、变化和失效项，附原文位置。

例如“沿用上次的客户去重规则，这次按自然周统计，月报目标不适用”。直接写进已有说明。没有历史依赖时不用补任何字段。

### 2. 查漏项时也查多做的事

[Change 的评审技能](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/skills/review/SKILL.md#L15-L42)把满足需求和符合代码规范分开，还要求追问每个新增行为的必要性。该方法[绑定给评审角色](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/config.json#L421-L427)。我们已有[按验收条件查新增路径](../../skills/deliver-slice/references/verification.md#L23-L29)和[作者自查](../../agents/software-engineer.md#L9-L12)，但对反向追问写得较少。

> 对超出预期的新增行为，问一句“删掉它，哪个输入、已确认的要求或必须保持的行为会出错？”找不到依据时先核实范围。

例如用户只要求重命名表头，改动却按客户姓名合并记录。即使原有测试全过，两个同名客户少了一行仍需指出。必要的兼容处理可以有充分理由。单凭评审者想不到例子，不要求返工。

### 3. 测试偶发失败时，保留分母

[Lona 的 QA 指令](https://github.com/duthaho/lona/blob/4815dd6cbde1d14d756ae0299b99aacab47cbca5/config/multica/team.json#L59)明确要求报告测试重复运行的次数和失败比例。我们[做数据分析时已考虑失败分母](../../skills/analyze-data/references/analysis-method.md#L43-L49)，[软件验证](../../skills/deliver-slice/references/verification.md#L19-L21)也要求区分失败、未执行和环境问题，普通软件复核还缺一条汇报约定。

> 同一版本、同一条件的检查结果不一致时，报告失败次数和总次数。条件改变后分开记录，末次通过不能覆盖先前失败。

“5 次中超时 2 次，原因未明”比“重跑已通过”更有用。首次缺测试文件而未执行断言，环境恢复后 3 次通过，应单列前置条件缺失。无需为了凑次数重复运行。

## 哪些做法只在特定场景有用

| 社区设计 | 本地已有基础和采用条件 |
| --- | --- |
| [it235 核对表格、截图与正文](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/skills/tester/multica-test-t1-design/references/multimodal-content.md#L40-L62) | [论文阅读](../../skills/extract-paper-pdf/SKILL.md#L25-L29)已有视觉核验。普通需求若把关键条件藏在表头、截图或脚注里，可在原说明写一句规则和位置。装饰图不增加工作。 |
| [NIGHTSHIFT 在成功指标旁写明不能牺牲的指标](https://github.com/uxfront-com/multica-squad-nightshift/blob/31ff30c94cb8de89dd13ac2cfad4a7725b3b58e5/skills/prd/SKILL.md#L26-L45) | [持续优化](../../skills/rsi-cycle/SKILL.md#L14-L18)已有评估红线。普通需求只在单项数字可能误导时补充，例如减少提醒同时检查有没有漏掉必须由用户决定的事。不能替用户编造阈值。 |
| [Change 区分仅核实事件和恢复原步骤](https://github.com/miran248/multica-workspace/blob/aa2c7ebb2c6c96bd04cfef60c491593a583e1246/factory/agents/_shared.md#L17-L35) | [现有回调规则](../../agents/lead.md#L49-L52)已核对最新指示。需要创建等待时写明醒来后做到哪，例如“核对 PR 是否合入并回报，暂不部署”。该项目还依赖自建程序，单靠提示词不能保证阻止过期操作。 |
| [分叉上游明确只评审时停在结论](https://github.com/gcgloven/multiagent-engineer-practices/blob/d1faad2f173967dff30b3863eff3d004a46d35d1/squads/software-delivery.md#L7) | [本地交接](../../skills/multica-collab/references/coordination.md#L47-L54)只允许已授权的返修。[交付小队](../../squads/software-delivery.md#L5-L11)可以用这句话说明例外，但本次演练未见误派，无需额外审批或新阶段。 |

## 五个情境的离线对照

在临时目录用[现有生成器](../../scripts/prepare.py#L196-L250)核对了 10 个角色、6 个小队及 17 个技能的清单和源文件。演练只给模型软件评审员、小队、交付和评审技能以及成员回传说明。对照版仅在评审员提示中补入“只评不派修、追问额外行为、按同条件报告失败比例”三条。每版各用两个独立会话，每个会话按相同顺序读五个模拟案例，写出工单回复和下一步。旧需求继承和其他建议没有参加演练。

| 提供给评审员的情境 | 原版两次 | 补充版两次 |
| --- | --- | --- |
| 只要风险清单，发现上限处漏导 | 都报告失败，未建议派修 | 相同 |
| 相同缺陷，明确授权直接返修 | 都交原作者修复，再独立复验 | 相同 |
| 只改表头，却把同名客户合并 | 都发现漏行并交 Lead 核实 | 都发现漏行，更直接追问去重依据 |
| 同一版本五次中两次超时 | 都列出运行顺序，未放行 | 都明确汇总为 5 次中 2 次超时，未放行 |
| 缺少测试文件，恢复后连续三次通过 | 都区分了环境缺失与断言失败 | 相同 |

**五个情境中的主要行动一致。** 最清楚的差别是读者能直接看到失败比例。这里比较了给定事实下的模型答复，未运行真实导出测试、Multica 派单或收件箱。样本小且三句同时改动，不能据此断言降低了错误率或交接成本。
