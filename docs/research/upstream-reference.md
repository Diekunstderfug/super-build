# 上游技术栈、设计取舍与技能选用

Super Build 从 [Multica Engineer Practices · `9faee7f`](https://github.com/gcgloven/multiagent-engineer-practices/tree/9faee7f83c634db6c05ec5efb54c0e2b69c5a835) 分出。**最值得保留的是让专家独立完成工作，让 Lead 根据证据决定何时继续、换方法或交付。** 用户可以从一次完整的答复判断结果。

2026-12-19 核对。原版以分叉点为准，本地对照版本为 `5373838`。查历史设计直接用本文，选方法看[本地技能](#按任务选本地技能)，需要补能力再看[外部套件](#成熟技能套件和参考来源)。当前授权、安装版本和线上行为以本次任务的证据为准。

## 技术栈与职责

| 层次 | 原上游实际使用 | 给维护者的提示 |
| --- | --- | --- |
| [角色与工作流](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/scripts/catalog.py) | Markdown 角色说明、可组合的 `SKILL.md` 方法包、小队策略、项目与工单上下文。Python 注册表负责角色绑定和成员配置。 | 专长写在角色里，方法放技能，流程和停止条件归小队，具体目标与授权归任务。开放研究有独立的共享策略。 |
| [执行与回调](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/README.md#L21-L46) | Lead 在工单里点名派发一次就退出，执行者的结果评论唤醒 Lead。Multica 和选定的运行时负责执行。 | 派发前查重，等待期间无需轮询。项目本身提供配置、工具和范例，LangChain 仅作设计参考。 |
| [主机与配置](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/docs/new-workspace-pilot.md#L1-L12) | Linux、Git、Python 标准库、TOML、venv/pip、Multica CLI 与 JSON。质量包需 Python 3.11+，完整研究包需 3.12+。原版要求 CLI 0.7.1+。 | Super Build 的[安装基线](../guides/multica-installation.md)已升到 0.13.0+。按角色选运行时，区分安装预览、应用、回读与实际任务验证。 |
| [打包与校验](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/scripts/prepare.py#L74-L133) | 合成共享规则与角色或小队正文。技能按路径排序、固定 ZIP 元数据，`bundle.json` 记录 SHA-256。 | [当前编译器](../../scripts/prepare.py)直接盘点 UTF-8 源文件，保留完整目录、路径校验与摘要。[安装器](../../scripts/install_multica.py)按版本更新并回读。 |
| [工程质量](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/scripts/quality_check.py#L62-L144) | [质量环境](../../requirements-quality.lock)包括 pytest、coverage、Tree-sitter 和 EDN 解析。`quick-mvp` 跑基线，`standard` 加 Python Ruff 检查、Crapper 复杂度与覆盖率、Dryer 重复检查，`rigorous` 再加 Mutator 变异测试。 | [工具版本](../../toolkits.lock.json)按 Git 提交固定。检查实际执行的测试、分析范围、覆盖缺口与存活变异。工具退出码不能代替独立评审。 |
| [研究与 PDF](../guides/pdf-capabilities.md) | [研究环境](../../requirements-research.lock)含 NumPy、Matplotlib、pypdf、pdfplumber、pypdfium2。论文方法要求对照渲染页核查关键图表和公式。 | Docling 程序和模型需另配。技能绑定、文件转换、读完论文、复现实验分别举证。 |
| [验证](../../VALIDATION.md) | GitHub Actions 在 Ubuntu、Python 3.12 上跑 `unittest`、模拟 CLI、两个教学示例和打包。 | [数量解析](../../examples/analytics-to-engineering.md)和[文章预览](../../examples/code-to-reliable-delivery.md)可离线运行。[研究到 MVP](../../examples/research-to-mvp.md)是说明性案例。主机工具和真实回调另验。 |

若要定位平台本身的问题，可参考 [Multica v0.13.0 架构](https://github.com/multica-ai/multica/blob/v0.13.0/README.md#architecture)。Web 用 Next.js，桌面用 Electron，移动端用 Expo / React Native，服务端用 Go、Chi、sqlc、WebSocket 和 PostgreSQL 17，本机 daemon 启动 Agent CLI。使用已部署的 Multica 时无需在本仓库搭建这些服务。

## 改流程时要保留的判断

| 遇到的情形 | 上游优点与可观察结果 |
| --- | --- |
| 一个专家就能回答 | [直接交付](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/agents/common.md#L5-L11)。有独立问题、写入边界或验收需要时再分工。用户只要解释或计划，就在相应深度收尾。 |
| 多个执行者陆续回传 | [Lead 查重并核实新证据](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/squads/common.md#L138-L150)。已有同等工作就沿用。一个前提失效只重开受影响部分，保留仍然成立的结果。 |
| 需要拆分大任务 | [按可独立验收的成果拆分](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/squads/common.md#L82-L88)。每个写入目标有一个负责人。对同一成果的开发、复核、修复留在同一单，所有子单通过后还要演示整体结果。 |
| 研究没有找到正收益 | [分析与工程分别判断](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/squads/analytics-engineering.md#L11-L20)。区分代码正确、测量可信、用户获益。有效负结果可以回答研究问题。用户已要求执行的实验如果没跑，仍是交付缺口。 |
| 用户要深度论文评审 | [逐篇七节、每篇三项优先实验建议](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/squads/open-research.md#L18-L24)，用户明确缩小范围时按要求调整。先比较论文报告的数据，执行代码或基准另核授权。 |
| 评审返回 PASS、FAIL 或 BLOCKED | [按候选版本和验收范围处理](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/docs/leader-loop.md#L64-L77)。可选建议不触发返工。缺陷合批修复并复验相关回归。受阻时明确恢复条件。同一问题连续两次修复复验失败，停下该方法。 |
| 子单完成、PR 等待人审 | [子单保留细节，父单给出完整结论](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/squads/common.md#L104-L118)。正文给出关键数据、对照、必要图表和局限。用户保留 PR 审阅时，团队仍负责独立技术验证。 |

**本项目的取舍。** 上游给[需要独立复核的小任务](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/docs/software-review-handoff.md#L13-L17)默认一次整批修复及复验的机会。Super Build 仅在明确约定时设置[总修复上限](../../squads/common.md#consolidated-software-review-and-bounded-repair-policy)，仍保留同一问题的修复历史。按 [ADR-1](../adr/0001-autonomous-work.md) 分清停止当前方法、暂停受阻动作和结束任务。

## 按任务选本地技能

[原版注册表](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/scripts/catalog.py)有 **9 个角色、5 个小队、12 个技能**。Super Build 保留这些名称，增加 Advisor、`rsi-loop` 小队和下表最后五项技能，共 **10 个角色、6 个小队、17 个技能**。内容已有调整，成员与技能绑定看[当前注册表](../../scripts/catalog.py)。

| 需求 | 优先复用 | 谁负责判断 |
| --- | --- | --- |
| 问题、需求或术语不清 | [frame-problem](../../skills/frame-problem/SKILL.md) | Lead 或相应专家澄清目标、约束、替代解释和验收依据。 |
| 查证来源、拆解论文 | [investigate-question](../../skills/investigate-question/SKILL.md)、[review-paper](../../skills/review-paper/SKILL.md)、[extract-paper-pdf](../../skills/extract-paper-pdf/SKILL.md) | Scout 找来源，Paper Reviewer 复用原文并判断机制、创新与证据。 |
| 分析数据、验证假设 | [analyze-data](../../skills/analyze-data/SKILL.md)、[run-experiment](../../skills/run-experiment/SKILL.md) | Analyst 负责口径和实验，Verifier 独立核查重要结论。 |
| 设计系统、解释取舍 | [design-solution](../../skills/design-solution/SKILL.md)、[ub-design](../../skills/ub-design/SKILL.md)、[explain-work](../../skills/explain-work/SKILL.md) | Systems Engineer 负责技术设计，Product Manager 按需解释价值与行为。 |
| 实现切片、检查测试有效性 | [deliver-slice](../../skills/deliver-slice/SKILL.md)、[ub-coding](../../skills/ub-coding/SKILL.md)、[ub-review](../../skills/ub-review/SKILL.md) | Software Engineer 实现并自查，Test & Code Review Engineer 独立检查。 |
| 增补 · 依赖与改判 | [plan-work](../../skills/plan-work/SKILL.md) | Lead 从验收倒推，先查最能改变计划的未知项。 |
| 增补 · 授权内持续改进 | [rsi-cycle](../../skills/rsi-cycle/SKILL.md) | 每轮验证一个假设。目标达到即停，授权轮数是上限。 |
| 增补 · 平台协作与收件箱 | [multica-collab](../../skills/multica-collab/SKILL.md) | 各角色按需查派单回执、回调、状态与 Git 交付。排查打扰时按 [ADR-4](../adr/0004-low-interruption.md) 对照[实际收件箱](../workflow/pilot-acceptance.md#human-attention)。即便无人点名用户，[子单状态和最终报告](https://multica.ai/docs/inbox)仍可能触发通知。 |
| 增补 · 复用经验 | [team-memory](../../skills/team-memory/SKILL.md) | 项目日志记本地决策依据。可跨项目复用的经验由 Lead 按授权维护，历史经验不能授予权限。 |
| 增补 · 共享主机资源 | [check-host-resources](../../skills/check-host-resources/SKILL.md) | 派发或启动重型测试、构建或实验前，按主机和容器余量限制并发。Linux 快照只读，不申请资源或调整系统。 |

## 同机并发与资源余量

多项目共享机器时，派发人要合并估算同时启动的重任务，执行人要在实际运行环境复查。两个工作树即使各自限流，也可能同时用掉同一份余量。[check-host-resources](../../skills/check-host-resources/SKILL.md) 用只读快照帮助判断。快照不预留资源，已有队列或配额仍然有效。

| 证据 | 对 Agent 决策的影响 |
| --- | --- |
| [Claude Code 多会话构建反馈](https://github.com/anthropics/claude-code/issues/101193)与 [Vultron 测试事故](https://github.com/CERTCC/Vultron/issues/4809) | 不同会话可能同时放大负载。出现 worker 掉线时核对同一时段的内存事件，保留测试自身崩溃等其他解释。 |
| [machine-resources](https://github.com/galdre/skillz/blob/bb262645d5a0e14f28058d3eddd6a031a75cb534/skills/machine-resources/SKILL.md) 与 [K-Dense 的资源评估](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/get-available-resources/SKILL.md) | 派工时给出并发上限，按实际峰值和交互工作需要留出空间。连一个进程都放不下时，先做不争用资源的工作。 |
| [pytest-xdist 的并行参数](https://pytest-xdist.readthedocs.io/en/stable/distribution.html) 与 [KiroCrew 的跨工作树实现](https://github.com/kirodotdev/KiroCrew/blob/6f38648a6ba7c52825e122f1df287ea11d278fa9/xdist_budget.py) | 自动并发主要依据 CPU，多个工作树需要合计资源开销。共享槽位能约束同时启动的任务。当前技能只指导判断，未安装拦截器或调度服务。 |
| Linux 内核的 [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) 与 [PSI](https://docs.kernel.org/accounting/psi.html) | 核对当前组及可见父组的限额和使用量。结合近期停顿和计数增量判断当前压力，避免将累计事件或已占用的交换空间当成当次故障。 |

## 成熟技能套件和参考来源

以下按解决的问题选用。前三项已有[原版来源记录](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/THIRD_PARTY_NOTICES.md)。本地已有对应方法时直接复用，无需另装整套工具。

| 来源 | 哪个问题值得翻原文 | 本项目的用法与边界 |
| --- | --- | --- |
| [Multica Best Practices](https://github.com/it235/multica-best-practices) | 需求怎么追到测试和验收？查 `multica-pm-requirement-spec`、`multica-technical-design`、`multica-test-t1-design`、`multica-test-t2-coverage`、`multica-verification`。 | [逐项对应](../skill-design.md#concepts-carried-over-from-the-reference)。保留职责分离和证据追溯，Lead 复用有效的独立结论。 |
| [Matt Pocock · Skills for Real Engineers](https://github.com/mattpocock/skills) | 领域建模、深模块、原型、诊断和行为测试。可查 `domain-modeling`、`codebase-design`、`prototype`、`diagnosing-bugs`、`tdd`、`code-review`。 | 借鉴小而可组合的方法。代码看可复现行为，模型判断按 [ADR-2](../adr/0002-model-evaluation.md) 对照情境。官方套件与本地适配分开维护。 |
| [Uncle Bob · ub-mode](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md) | 如何按风险检查边界、复杂度、重复和测试有效性？ | 已分成三个 `ub-*` 方法。原版参考 `57a8bdd`，当前参考 `3da62bf`。三个质量工具另外安装和验证。 |
| [Superpowers](https://github.com/obra/superpowers) | 用 `brainstorming`、`writing-plans`、`dispatching-parallel-agents` 检查问题切分和依赖。 | [计划取舍](leader-planning-patterns.md)。按可独立验收的成果拆分。一次编辑、测试或提交本身无需一张子单。 |
| [gstack](https://github.com/garrytan/gstack) | 高风险操作与编辑范围保护可参考 `/careful`、`/freeze`。 | [历史借鉴](../../THIRD_PARTY_NOTICES.md#gstack--garry-tan)。当前协作助手已移除旧 hook 命令，不能据历史说明认定主机防护生效。 |
| [OpenAI Skills](https://github.com/openai/skills)、[Anthropic Skills](https://github.com/anthropics/skills)、[Docling](https://docling-project.github.io/docling/usage/agent_skills/) | 复杂 PDF 需要更好的页面渲染、表格或 OCR 时，查[可选能力](../guides/pdf-capabilities.md#actual-skill-options)。 | 在实际执行环境检查工具和访问权限。外部技能单独选择，科学判断仍归论文评审。 |

还有两组可直接查阅的设计笔记。[Oh My Pi 与 Oh My OpenAgent](leader-planning-patterns.md)分别提供规划、反证和委派思路，[异步 Advisor](omp-advisor.md#super-build-adaptation-on-multica)取自 Oh My Pi。[记忆设计](../skill-design.md#what-belongs-in-team-memory)汇总 Letta、Claude Code 和 Hermes 的检索、选择性保存与纠错经验。这些参考没有引入相应框架的运行依赖。

## 何时重新核对

- **沿用已有结论**。常规选技能、解释设计、检查上游优点是否保留，先读对应小节和本地文件。需要精确原文时，完整克隆中可直接运行 `git show 9faee7f:squads/common.md` 或 `git diff 9faee7f -- scripts/catalog.py`。
- **只查变化的部分**。用户要求最新信息、升级版本、改动依赖或绑定、实际行为与记录冲突、准备引入外部内容时，查对应版本的源码、工具回执和[来源声明](../../THIRD_PARTY_NOTICES.md)。核实后更新相关行及依据，保留原分叉点。

### 迁移时容易误用的三个旧结论

以下差异在 `5373838` 核对。切换版本时按对应文件复查。

| 要保留的能力 | 已知差异 |
| --- | --- |
| 增加小队时保留自定义技能 | 上游[增队测试](https://github.com/gcgloven/multiagent-engineer-practices/blob/9faee7f83c634db6c05ec5efb54c0e2b69c5a835/scripts/test_install_multica.py#L120-L141)依赖 `--reuse-existing`。该版本已移除这个选项，[更新现有配置](../guides/multica-installation.md)可能替换额外绑定。 |
| 用完整基线判断质量 | [标准档](../../scripts/quality_check.py#L180-L187)默认跳过单独传入的 `--test-command`。若覆盖率命令只跑子集，需加 `--run-baseline` 并核对实际执行结果。 |
| 派单前识别已有子单 | [Multica CLI 的子单输出](https://github.com/multica-ai/multica/blob/v0.13.0/server/cmd/multica/cmd_issue.go#L1508-L1541)按 `stages` 和 `unstaged` 分组。`5373838` 的预检只接受数组。[当前预检](../../skills/multica-collab/scripts/multica_collab.py#L1080-L1169)已恢复分组解析，按任务 ID 排除自身。[0.17 派单评估](multica-0.17-dispatch.md)记录了离线回放和仍需核对的行为。 |

## 2026-12-20

本次对照[分叉点以来的 6 次上游提交](https://github.com/gcgloven/multiagent-engineer-practices/compare/9faee7f83c634db6c05ec5efb54c0e2b69c5a835...d1faad2f173967dff30b3863eff3d004a46d35d1)，下次从 `d1faad2` 继续核对。

- [安装和刷新](../guides/multica-installation.md)增加可选团队前缀、队长身份核对和共享技能更新失败时的处理。保留按修订号写入、纯文本技能包、仅刷新内容和 direct 交接。
- [独立审查](../../skills/ub-review/SKILL.md)补充复审范围、证据失效和问题重开条件。[试点](../guides/new-workspace-pilot.md)保留原 P10，另选 P12 和 P13 对照验证。沿用本地同一问题连续修复失败的计数方式，不给所有小任务设一轮上限。
- [PDF 依赖](../guides/pdf-capabilities.md)独立预览、检查和安装。默认安装流程不下载模型，也不调用该安装器。
