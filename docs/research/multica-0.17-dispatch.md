# Multica 0.17 派单与协作实践

**核心分工和证据复核符合社区方法，派单可靠性只落实了一部分。** 本次修正了小队同步和派单前检查。0.17 的停放、回传和人工决策已有协作规则，试点脚本仍沿用旧的启动假设。用户收到几次提醒还取决于每张单的订阅和在途工作。

2026-12-19 对照本地 `5373838` 及本次工作区改动。平台行为以 [Multica v0.17.0](https://github.com/multica-ai/multica/releases/tag/v0.17.0) 及同版本内置 `multica-platform` 为准。社区方法看 [it235 · `1424872e`](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/docs/zh_CN/FLOW.md#L130-L165)，分叉前的设计看[原上游参考](upstream-reference.md)。安装器的最低版本仍为 0.13.0。下文区分了代码、给模型的指令和后续建议。本次使用源码与隔离的本机 CLI，未向工作区派单。

**同步回放。** 让本机 0.17.0 CLI 只连接模拟服务。六个小队各模拟新建一次，再把模拟状态改回 `leader` 并刷新一次。共 12 次小队更新，逐次核对请求体中的 `handoff_mode=direct`，回读的队长、名册、角色和指令一致。这个检查覆盖 CLI 传参，真实成员能否按预期交接仍要看运行记录。

## 一项改动怎么走

例如，用户要求修复导出错误，保留 PR 审阅。用已有验收条件复现，工程师交出候选版本和自测结果。工作流或 Lead 安排独立评审。若评审者发现范围内的缺陷，且无需等其他结论，就直接交原作者修复。新候选回到同一单复验。Lead 对照最初请求，确认整条导出路径，再在约定的审阅点给出 **PR 链接、候选提交、独立结论、未验项和剩余风险**。只有修复会改变已接受的口径、缺少授权等情况才提前请用户决定。审阅、合并和发布分别按授权执行。

| 环节 | 落实程度 | 维护时要保留的行为 |
| --- | --- | --- |
| 专家直达与小队 | [安装器](../../scripts/install_multica.py#L478-L533)已修正，模拟安装通过 | 一个专家能完成就直达。派给小队先唤醒 Lead。所有受管小队按 [ADR-5](../adr/0005-direct-handoff.md) 同步为 `direct`。小队单有成员简报，单独指派的子单需补齐范围、证据、权限和回传路径。[小队协议](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/squads.md#L170-L205) |
| 工作流交接 | [指令覆盖](../../skills/multica-collab/references/coordination.md#follow-the-project-workflow)，安装时保留项目配置 | 当前负责人按固定路线或 By instructions 选状态。已有处理人就查接手结果，避免再点名。交给真人时只变更负责人。无处理人时，当前运行继续有权完成的工作。遇 `workflow_step_moved` 重读最新步骤。[步骤规则](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/projects.md#L214-L246) |
| 派发与回执 | [指令覆盖](../../skills/multica-collab/references/coordination.md#dispatch-once)，预检已离线复测 | 无已有交接时，按名册精确点名，每个就绪产物派一次。评论按目标查 `trigger_outcomes`，状态和指派查 `run_outcome`、实际负责人及运行。评论保存、拒绝、延后和已合并到已有运行要分开处理。[回执规则](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/mentions.md#L182-L215) |
| 成员回传 | [指令已调整](../../skills/multica-collab/references/coordination.md#return-work) | 仅本队同单、授权明确且无人接手时，在结果里只点名一位接手成员。阻塞、并行汇总、需 Lead 决定或已完成时无点名回传。Lead 在本轮工单记录一次 [`squad activity`](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/squads.md#L75-L96)。单独委派另核回调，`--parent` 只指定线程。 |
| 漏派与回退 | [指令已调整](../../skills/multica-collab/references/coordination.md#check-comment-delivery) | 保留已送达的请求。全部点名被拒时仍可能回到 Lead，回执不列出隐式路由。[`handed_to_leader`](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/squad_handoff.go#L164-L200) 表示交接达到上限。先核对 Lead 运行，避免重复触发或编辑撤销已接手的任务。 |
| 拆单与等待 | [分工原则一致](../../squads/common.md#L71-L75)，效果待实测 | [官方默认一单一个实现者、一份 PR](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/sub-issues.md#L10-L38)。同一成果的实现、独立评审和修复留在一起。单独可验收、可独立合入或确有独立责任边界时才拆，并在父单说明理由。大 PR 用分段提交和审阅说明。 |

## 项目巡检、返修与经验复用

**先查记录，再决定是否需要行动。** 这三个步骤可以分别使用。只问项目近况时，Lead 在原会话汇报，保留各工单的负责人、状态和停止条件。

### 只读巡检指定项目

在仓库根目录运行下面的命令。`workspace` 和 `project` 填已获授权的工作区和项目完整 UUID。项目短 ID 会让 CLI 先遍历其他项目，巡检会在调用 CLI 前拒绝它。

```bash
helper=skills/multica-collab/scripts/multica_collab.py
python3 -B "$helper" --workspace-id "$workspace" project-audit --project "$project" --idle-hours 24 --pretty
```

1. **核对范围。** 按项目[分页读取](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue.go#L1084-L1127)可见工单，核对总数、偏移、项目归属和唯一 ID。[CLI 默认列表](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue.go#L587-L591)包含完成项，排除已取消及同类自定义状态。清单不完整就停止。单张工单的详情读取失败时，保留其他结果，标记 `unknown` 和 `complete=false`，返回非零退出码。
2. **筛选候选。** 默认检查最近 24 小时没有活动的工单。终态只计数。默认跳过未指派的 Backlog 草稿，已指派的 Backlog 仍查，暂停或归档项目单列。长时间没活动可以有合理原因，频繁留言也可能没有进展。
3. **检查接手证据。** 区分同单执行、排队、等待目录、人工负责、未答问题卡、阻塞依赖、唤醒规则和未结子单。看不到接手迹象时查最新产物、项目工作流、人工停点和回执。长运行则查最近一次有意义的变化。详细字段见[巡检指引](../../skills/multica-collab/references/project-audit.md)。
4. **给用户一份可判断的答复。** 写清核对时间、可见范围、缺口、需要人决定的事和其他异常的下一负责人。常规等待合并说明。例子是“12 张可见工单，1 张详情未读到。导出单没有可见运行或回调，建议原负责人核对最后一次交接。另一单在等测试目录，无需催办。”巡检不发评论、不改派、不启动修复。若另获恢复授权，在原单重新检查当前状态。

查待答问题时用 `--idle-hours 0`，逐项看 `question_ids`。每个 ID 代表一张未答卡，一张卡可含多个问题。运行中、人工负责、阻塞或存在依赖的工单保留原信号，同时列出未答卡。0.17 的[近期线程查询](https://github.com/multica-ai/multica/blob/v0.17.0/server/pkg/db/queries/comment.sql#L364-L373)缺少问题卡字段，默认评论窗口又可能省略不完整的线程。巡检改用[按时间读取原始行](https://github.com/multica-ai/multica/blob/v0.17.0/server/pkg/db/queries/comment.sql#L70-L76)，仅取正文摘要。达到 [2,000 条上限](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/comment.go#L1206-L1222)时按未核实处理。

**2026-12-20 补充。** `--idle-hours 0` 覆盖所有可见的非终态工单，包括近期工单。未指派的 Backlog 草稿和非活跃项目中的工单只读评论查卡，保留停放状态。默认巡检没有检查这些评论，不能据此断言没有待答问题。

### 返修前比较上次实际检查过的版本

复用同一条缺陷记录和[原有预检](../../skills/multica-collab/references/cli-primitives.md#compare-a-repair)。用工具从上次复核记录中提取完整提交号，保存到 `previous`。将 `repo` 指向本次候选的检出目录，`issue` 填原工单编号。

```bash
python3 -B "$helper" --workspace-id "$workspace" preflight --issue "$issue" \
  --repo "$repo" --previous-candidate "$previous"
```

先核对 `repair.candidate_sha` 对应待验版本。提交号不同而 `same_tree=true` 代表提交内容相同。内容不同时，先看 `changed_files` 和最多 20 条路径样例，再看与原缺陷有关的实际差异和复现结果。未提交改动单独看 `git.dirty`。写入失败、空提交或无关修改都不能证明已修复。新材料可以改变同一版本的判断，未执行完的检查也可恢复。只有相关修复经复验仍失败才记一轮，同一问题两轮失败后[停止重复该方法](../workflow/software-review-handoff.md#default-sequence-and-stop-boundary)。

### 把值得复用的判断留下来

按[团队记忆](../../skills/team-memory/SKILL.md)在指定的项目日志记录决策、依据、适用条件和重查条件。失败修复留下仍能复现的输入。可信的负结果注明比较条件，未跑或测量失效保留为未知。跨项目只共享有独立授权且能安全复查的经验。若修订历史会暴露私有工单，即使正文已脱敏也留在原项目。巡检结果默认留在本次答复。

## 三处派单风险

### 1. 子单格式与同单查重已在本地修复

**离线复现。** 用与官方标签相同的 CLI `0.17.0 / 1d0a81802`，隔离配置，把服务端换成只返回合成数据的本机服务。分别提供零张子单、一个分阶段加一个无阶段子单。两次 [`issue children --output json`](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue.go#L1644-L1694) 都返回 `{total, stages, unstaged}`。同样的输入下，`509b8b3` 的 `preflight --no-git` 两次成功，修改前的解析器两次报 `Expected JSON array from issue children`。旧测试只给数组，漏掉了这个回归。[新增用例](../../scripts/test_multica_collab.py#L684-L743)覆盖同单其他成员、分组与空响应、自定义终态、缺项和重复 ID。

[现有预检](../../skills/multica-collab/scripts/multica_collab.py#L1088-L1134)已通过上面两组回放。它兼容旧数组，合并各阶段与未分阶段的子单，核对数量和身份，优先按 `status_category` 判断终态。[同族运行](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/issues.md#L353-L383)的[本地预检](../../skills/multica-collab/scripts/multica_collab.py#L1338-L1383)只排除 [`MULTICA_TASK_ID`](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/daemon/daemon.go#L223-L229) 匹配的本次任务，保留同一单上的其他成员。列表有截断提示时还要查同单活动、相关线程和负责人。并发检查无法锁住其他运行。

### 2. 待批准子单需要真正停放

旧规则把 `backlog` 当成固定停放区。[0.17 新工作区默认允许 backlog 自动启动](https://github.com/multica-ai/multica/blob/v0.17.0/apps/docs/content/docs/assigning-issues.mdx#L63-L70)，已有工作区沿用原设置。[创建支持 `--no-start`](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue.go#L763-L768)，它只抑制这一次写入。已更新[小队规则](../../squads/common.md#child-issues-and-sequencing)和[协作技能](../../skills/multica-collab/references/coordination.md#children-and-waits)。

- 未获建单授权就留在计划里。只获建单授权时，按[运行简报](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/daemon/execenv/runtime_config_sections.go#L988-L1004)或工作区状态设置确认哪一列关闭了自动启动。0.17.0 的 [`issue-status` 输出](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue_status.go#L32-L45)会丢掉 `parks_agent`，字段缺失无法证明安全。
- 有停放列就选工作流允许的停放列。没有时，选无自动交接的列并保持未指派，在计划里写明拟任负责人。创建后核对实际负责人、状态和运行。无法确认时保留草案。授权后再解除停放或指派一次。
- 同一父单的整批先后用 `--stage`。只等某一张单或跨父单用 `--blocked-by`。取消也能解除依赖，`in_review` 仍未结束。[系统唤醒](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/sub-issues.md#L72-L95)在阶段结束且下一阶段需要提升或指派时、以及子单全部结束时通知父单负责人。父单停放时延后。若要在子单等评审或受阻时回到 Lead，复用已有回调，缺失才加有截止时间的定向等待。

### 3. 试点脚本仍可能错派、漏派或重复建单

[试点脚本](../../scripts/pilot_issues.py#L182-L232)先创建 `backlog` 单，之后才用 `--no-start` 指派。[入口工作流](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/issue.go#L3746-L3762)可能在创建时接手。反过来，若两列都自动启动、负责人没变且没有工作流交接，`backlog → todo` [本身不会触发运行](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/issue_trigger.go#L133-L152)。脚本只确认离开了 `backlog`，`launch requested` 不能证明派单成功。

[查重](../../scripts/pilot_issues.py#L115-L140)以项目搜索返回 100 条判断截断，工作区搜索没有同等检查。[服务端上限是 50 条](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/issue.go#L1390-L1402)，[此版 CLI 搜索](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_issue.go#L889-L893)没有分页参数。结果达到上限时，先缩小查询并逐项核对批次和工单身份。操作前见[试点限制](../guides/new-workspace-pilot.md#optional-multica-features)。

## 为什么子单仍会出现在主收件箱

**`direct` 只改变谁接下一步。** 即使没有点名用户，执行者交付后、评审开始前，用户也可能收到子单通知。应分开检查两条路径。

1. **状态提醒。** 开启状态变化提醒后，子单状态也能通知父单订阅者。子单评论不会通过这条路径上浮。[收件箱规则](https://github.com/multica-ai/multica/blob/v0.17.0/apps/docs/content/docs/inbox.mdx#L37-L53)
2. **子单自己的评论提醒。** 由真人发起且来源可追溯的委托链，可能让发起人以 [`delegated` 身份订阅子单](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/attribution/attribution.go#L498-L518)。默认关闭[中间交接提醒](https://github.com/multica-ai/multica/blob/v0.17.0/apps/docs/content/docs/inbox.mdx#L166-L178)时，平台仍会按每张单的[活动任务与有效等待](https://github.com/multica-ai/multica/blob/v0.17.0/server/pkg/db/queries/issue_notify_cursor.sql#L66-L83)决定何时发送[待发评论](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/server/notification_turn_settlement.go#L339-L379)，另有[最长静默时间](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/server/issue_notify_sweeper.go#L21-L26)。父单上的等待能唤醒 Lead，却挡不住子单本轮结束时的报告。

因此先减少同一成果的拆单。需要独立子单就保留真实状态、证据和必要的回调。按[低打扰场景](../workflow/pilot-acceptance.md#human-attention)核对用户实际看到的内容。不能靠提前标记完成、擅自退订或省略复核达成目标。

## 其他成熟功能如何采用

| 能力 | 当前选择与限制 |
| --- | --- |
| [原生问题卡](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/questions.md) | [已区分两种等待](../../skills/multica-collab/references/iteration.md#mandate-and-checkpoints)。仅在简报支持且需要人决定时使用。成功发卡后本轮结束，状态不动。普通跟帖仅供讨论，提交答案才恢复。平台选择的[收件人](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/server/notification_question.go#L17-L24)和有权作业务决定的人可能不同，恢复前核对身份、时间和范围。 |
| [PR 关联和唤醒](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/service/builtin_skills/multica-platform/references/issues.md#L16-L61) | 交给用户审阅时提供链接。需要原生等待时，先用 `issue pull-requests` 确认关联。`--until-pr checks` 可由任一关联 PR 的新检查唤醒，逐项核实目标提交和必需检查。[合并后改状态](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/pr_auto_complete.go#L32-L45)还受项目工作流及单据设置影响。 |
| [技能启用与可见性](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/skill.go#L3079-L3130) | [安装器](../../scripts/install_multica.py#L339-L346)只核对绑定 ID。禁用技能仍可能出现在绑定列表，更新也可能保留禁用状态。应另外核对 `enabled` 并尊重访问范围。一次性 `$` 选用技能和限制可见成员按需使用。 |
| 工作区与自动化 | 0.17.0 CLI 离线拒绝 [`config show --output json`](../../scripts/_multica_cli.py#L111-L119)，显式填 `workspace_id`。自动化订阅者用成员 UUID。[CLI 将姓名解析为 ID](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_autopilot.go#L1188-L1210)，[本地比较](../../scripts/configure_project.py#L515-L530)直接比对原配置和[返回的 ID](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/autopilot.go#L202-L208)，用姓名可能重复报变更。 |
| [其他 0.17 功能](https://github.com/multica-ai/multica/blob/v0.17.0/apps/web/features/landing/i18n/zh.ts#L302-L335) | 可按需使用 `issue get --fields` 或 `--compact` 减少重复读取。保留验收依据与权限上下文。额度展示、桌面端偏好和一次性技能选择无需加入每轮派单。 |

## 与 Multica Best Practices 的取舍

| 社区实践 | 本项目判断 |
| --- | --- |
| [能力分层](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/docs/zh_CN/role-skills-architecture.md)与[平台适配](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/docs/zh_CN/platform-collaboration.md) | 已采用。角色负责专业判断，技能提供方法，小队选流程，项目和工单保存上下文。优先利用内置 `multica-platform` 和共享 `multica-collab`。 |
| [常规派发与回传](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/squad/software-development/squad.md#L94-L109) | 保留原单、明确负责人、交付物与证据、派完退出。成员直接交接是有意调整。Lead 仍负责首步、例外、整体结果与人审交接。 |
| [逐项验收](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/skills/leader/multica-verification/SKILL.md#L17-L43) | 社区示例由 Leader 复跑或引用对应 CI。本项目由合格且独立的专家验证，Lead 对照原请求检查覆盖范围与整体演示。缺候选身份、有效证据或独立性时补验。 |
| [加强评审](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/squad/software-development-reviewed/squad.md#L61-L65)与[缺陷修复](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/squad/bug-fix/squad.md#L36-L50) | 按风险选评审，已知缺陷复用既有契约。固定 G0/G4 签字、全套专审和三次返工属于特定模板。同一问题两次修复复验失败后[停止重复当前方法](../../squads/common.md#consolidated-software-review-and-bounded-repair-policy)。保留专家直达、开放研究和可靠负结果。 |

下一步先按[发展顺序](../design.md#development-priorities)修复试点启动与查重，再对照[成员交接](../workflow/pilot-acceptance.md#direct-handoff)和收件箱场景验收。离线结果只能证明配置和数据处理，实际执行与通知仍需获准后确认。
