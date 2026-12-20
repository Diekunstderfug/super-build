# Orca Bots 小队如何管理本机多个项目

**建议建一个四人 Bot Group。项目总管负责跨项目判断，三位常驻负责人分别跟进一组项目。** 用户平时只找总管，需要细节时直接找对应负责人。临时 worker 承担一次实现、分析或独立检查。新增仓库时先确定由谁负责，通常无需再建 Bot。

**复用 Super Build 已有的协作体系，独立运行在 Orca。** [同一编译器](../../scripts/prepare.py)组合共享契约、专业角色和小队策略。14 个专业方法、团队记忆和主机资源检查沿用原文，派工、回信和状态改用 [Orca 协作技能](../../integrations/orca/skills/orca-collab/SKILL.md)。Orca 端无需 Multica 安装、配置、账号、工单或服务。见[本机接入指南](../../integrations/orca/README.md)。

依据 [Orca v1.4.314](https://github.com/stablyai/orca/releases/tag/v1.4.314)、Super Build 的本机源文件和 [Multica Best Practices](https://github.com/it235/multica-best-practices/tree/1424872e13725bc052c1b9017f877057dba678f4) 的协作方法。2026-12-19 已核对本机项目和工作区，以下小队分工尚未部署。

## 用户从一个入口得到什么

例如，用户问“今天先看什么？导入和报表能一起交付吗？先别改代码。”下面用虚构数据演示总管应该交出的答复。

> **先查报表有没有消费新批次。** 三个项目中有两个能核实。导入已写入批次 42，报表最后一次可见的是 41。两边的单测都通过了，尚无证据证明用户能看到批次 42。
>
> | 项目 | 最新依据 | 下一步及负责人 |
> | --- | --- | --- |
> | 导入服务 | 10:20 写入记录，批次 42 | 业务负责人保留批次与接口版本 |
> | 分析报表 | 10:35 读取记录，批次 41 | 分析负责人建议核对消费记录 |
> | 发布工具 | 原工单暂不可读 | 工程负责人待核实，当前无法判断发布准备度 |
>
> 本轮只汇总，没有启动修复、补测或发布。若要验证联合交付，最小检查是对同一批次核对写入、读取和最终显示。

若用户随后授权联调，总管指定一位集成负责人，记录各仓的候选提交、接口或数据版本、同一输入和最终可见结果。若用户只要分析，就停在证据和建议。**汇总进度、验证能否一起交付、实际合并代码是三个分别授权的动作。**

## 组队与长期分工

| 常驻 Bot | 长期负责 | 什么时候需要它 |
| --- | --- | --- |
| 项目总管（Lead） | 全部登记项目的目标、优先级、依赖、用户决定和最后一份答复 | 接跨项目请求、处理冲突、对照证据决定继续或停下 |
| 业务负责人 | 一组相关服务和数据接口，各仓保留自己的任务与版本 | 定位上游变化、下游影响、依赖是否已满足 |
| 分析负责人 | 研究、数据和实验项目的依据、对照与局限 | 识别口径变化、复核可比性，保留有价值的负结果 |
| 工程负责人 | 工具、自动化与交付项目，按需组织联调 | 分清代码已改、检查通过、已部署和线上已生效 |

按访问边界和业务关系分组。一个项目只指定一位负责人，同一仓的不同工作树沿用项目归属。若两项工作争用测试库、设备或写入目标，总管先决定顺序。若某项目需要独立权限、记忆或独立入口，再拆出新 Bot。实质代码和重要结论始终保留[独立复核](../workflow/rules.md#independent-verification)。可以让合格的新 worker 承担复核，作者不能自批。

**先登记，再接手。** 用私有表记录每个项目的准确仓库路径或 Orca 标识、常驻负责人、当前目标、权威记录、可读写范围、可共享内容和停点。复用[项目说明](../../templates/project.md)和[任务简报](../../templates/task.md)。负责跟踪不代表接管工作树。只有用户明确指定接管时才调整归属，详见 [Orca 接管说明](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/skills/guides/orca-cli/references/takeover.md#L7-L16)。

## 在 Orca 里建立小队

1. 在 [Bots](https://orca.dev/docs/bots) 核对已有成员。用各自的 `SOUL.md` 写职责、项目范围、证据和停止边界。已有 Bot 可只补小队约定，保留原记忆与连接器。新增成员可从目录[审阅导入计划](https://orca.dev/docs/bots/import)，或在已有 Bot 的对话里提议创建。[创建卡片须由所有者确认](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/specs/bot.ts#L14-L42)，初次不附带工作树。
2. 把常驻成员加入同一个本机 Group，将 [Replies](https://github.com/stablyai/orca/blob/v1.4.314/src/renderer/src/components/bots/BotGroupReplyPicker.tsx#L61-L90) 选为项目总管。普通消息由总管首接，明确 [@成员](https://github.com/stablyai/orca/blob/v1.4.314/src/shared/bots/bot-group-mentions.ts#L249-L267) 时只找被点名的人。总管写报告时用普通姓名，避免再次唤醒同伴。
3. 总管的 Home Chat 用于只想看一份答复的请求。群聊用于有意公开的共同讨论。群里的[协作请求留在该群](https://github.com/stablyai/orca/blob/v1.4.314/src/main/runtime/rpc/methods/orchestration/messaging/bot-group-request-chat.ts#L7-L33)，[点名也可能被其他成员看到](https://github.com/stablyai/orca/blob/v1.4.314/src/shared/bots/bot-group.ts#L166-L218)。群历史有限且与 Home 分开，决定、版本和未验项要回到原记录。
4. 先只读试跑。按 [Orca 权限说明](https://orca.dev/docs/bots/security)核对所有者、运行工具、实际权限及继承的连接器。只有被允许共享的摘要进入群和总览。Bot 可以使用所有者权限，项目分工和单独的工作树都不能提供访问隔离。新会话可能继承 Full access，优先在支持审批的运行工具上试用 Ask for approval。

## 怎样汇总和推进

总管先区分用户要了解现状、调整优先级，还是推进具体工作。**查已有记录就能回答时，只由总管运行。**

| 请求 | 总管如何处理 | 项目负责人如何响应 |
| --- | --- | --- |
| “各项目现在怎样？” | 对照登记表、`repo list` 和 `worktree ps`，核实主机、完整分页和未覆盖范围。对每位成员查 [`bot item list --bot <名称> --all`](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/specs/bot-items.ts#L151-L184)，跟完游标，用 `show` 查决定、最近变化和已关闭结果 | 记录充足时无需响应。仅当缺口影响结论且允许问同伴时，总管按负责人合并为一次 `question`。只读盘点不启动开发、测试或交付 |
| “今天先做什么？” | 优先处理用户指定目标、临近的明确截止时间和能解除多方阻塞的前置工作。写清每项建议影响什么、谁能做、是否已获准。优先级冲突需要人取舍时集中提一次 | 报告已占用资源、依赖、尚缺材料和最小可验证的下一步。建议与已执行动作分开 |
| “推进这个结果” | 先查同一目标是否已有负责人和在途任务。已有 Item 沿用原记录，需要换负责人时才[改派](https://orca.dev/docs/bots#reassign-an-item)。新交付物可以用 `bot item add --for bot:<名称>`，它[已发出 handoff](https://github.com/stablyai/orca/blob/v1.4.314/src/main/runtime/rpc/methods/bots-items-add.ts#L69-L105)，无需再点名 | 拆出独立可验收的成果，限定工作树和写入目标。实现、复核和修复留在同一 Item，交付物负责人维护记录。总管只汇合结论、处理例外 |
| “暂停或改方向” | 先传达受影响的停止或纠正，核对实际执行是否停止，保留不受影响的结论。重启、重复信件或旧版本迟到时，重新核对原请求、当前版本和最后授权 | 逐项确认实际执行、未保存工作和恢复条件。无法确认原执行已停时，不启动第二个写入者 |

每次汇报标明时间窗口和覆盖范围。按项目列出最新可核实的变化、证据位置、阻塞、下一负责人和用户待决项。首次报告作为基线。没有记录就写“未核实”，没有新证据就写“自上次核对未见更新”。`in-progress` 卡片、`working` 会话、单项测试通过和整体交付分别陈述。工作区清单可能包含原始对话，只投影所需字段。

**回信与通知。** [咨询用 `question`、交办用 `handoff`，按消息 ID 回复](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/skills/guides/orca-cli/references/takeover.md#L59-L73)。每次回信都可能唤醒发起者，不另发“收到”。代建者给别人的 Item [追加评论也会发请求](https://github.com/stablyai/orca/blob/v1.4.314/src/main/runtime/rpc/methods/bots-items-maker-comment.ts#L1-L3)。普通 Bot 私聊的 `status` 只留记录，[群会话有例外](https://github.com/stablyai/orca/blob/v1.4.314/src/main/runtime/rpc/methods/orchestration/messaging/bot-status-note.ts#L42-L53)。日常进展由负责人更新自己的 Item。

**可选的固定汇报。** 先按需汇总，形成稳定需求后只给总管设一条[定时任务](https://orca.dev/docs/bots#put-it-on-a-schedule)。从希望收到报告的会话配置，检查实际运行位置和[结果去向](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/skills/guides/orca-cli/references/automations.md#L90)。不额外转发。只等外部条件时记录 `waiting` 和唤醒来源，等用户决定用 `needs-you`，自己的 worker 在执行时通常保持 `in-progress`。[状态和答复规则](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/skills/guides/orca-cli/references/items.md#L22-L53)不替代用户授权。即使只有一份摘要，仍要分别核对[完成、权限、失败提醒](https://github.com/stablyai/orca/blob/v1.4.314/src/renderer/src/components/settings/bots/use-bot-notification-toggles.ts#L11-L44)。

## 何时把多个仓库放在一起

只要统一汇报，各仓保持原有项目和工作树即可。确有联合开发需求时，再使用 [Multi-Repo Project / Task Folder](https://orca.dev/docs/model/multi-repo-projects) 选择相关仓库。它能并排展示改动和多份 PR 的检查结果。分别核对各仓基线、候选、目标分支和回退办法，同名分支不能证明版本匹配。普通目录、链接文件可能直接指向原件，项目级环境变量也可能传给所有成员，避免把整个开发目录一起接入。

一次联合验证只需要一条可追溯的组合记录。例如“导入版本 A2 + 报表版本 B1 + 批次 42 → 页面读到 42”。若读到 41，记录反例并交给负责该环节的人。若没有跑过，标为待验。A1 的旧结论只覆盖原组合。按[工作包](../../templates/work-package.md)保留一位集成负责人，按[软件交付规则](../../squads/software-delivery.md)保留独立判断与用户的 PR 审阅权。

## 已有框架如何在 Orca 工作

- **角色与方法。** [Super Build 的注册表](../../scripts/catalog.py)提供 10 个角色、6 套小队策略和 17 个技能。保留 Lead 的计划、专家直达、[开放研究](../../squads/research-common.md)和独立验证。常驻 Bot 按项目负责，按任务选方法。规划用 `frame-problem`、`plan-work`，交付用 `deliver-slice`、`ub-coding`，独立评审用 `ub-review`。研究可以得出可靠的负结果，不强制转开发。
- **社区实践。** 借用 [Multica Best Practices 的工作包表](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/docs/zh_CN/FLOW.md#L264-L294)和[逐项核验方法](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/skills/leader/multica-verification/SKILL.md#L17-L44)。把负责人、前置、交付物、证据和复核写在一起。其[平台层](https://github.com/it235/multica-best-practices/blob/1424872e13725bc052c1b9017f877057dba678f4/templates/zh_CN/skills/README.md#L3-L29)连接外部系统，未提供 Orca 小队调度。保留本项目按风险选评审、按用户要求确定检查点的做法。
- **同一套交接规则。** 沿用 [Lead 首派、成员直接交接与例外回退](../adr/0005-direct-handoff.md#谁接下一步)。在 Orca 中，唯一且已授权的下一步可交给同伴。多方结论、阻塞和最终验收交回 Lead。原 Item 保存候选、评审和修复历史。
- **角色简报。** [orca_brief.py](../../scripts/orca_brief.py)使用同一注册表和[合成逻辑](../../scripts/prepare.py#L196-L205)，直接提供完整的角色和流程正文，按需读取绑定的方法目录。[关联项目扫描](https://github.com/stablyai/orca/blob/v1.4.314/src/main/bots/bot-skill-projects.ts#L104-L117)先看 `.agents/skills`，再看 `.claude/skills`，会漏掉本仓顶层 `skills/`。交给 worker 时附上实际能读取的路径和本次范围。
- **项目总览。** [只读汇总](../../scripts/orca_overview.py)读取 Orca 本机登记和工作区，可附加负责人的 Item 计数。工作区按仓库汇总，Item 按负责人汇总。一个人负责多仓时，依据 Item 的实际关联逐项定位，不能把同一批 Item 算到每个仓。查看 [CLI 示例](../../integrations/orca/README.md#只读汇总)。

## 试点验收

| 请求或故障 | 必须能观察到的结果 |
| --- | --- |
| 普通群消息、显式点名、只问总管 | 普通消息只由总管首接。指定专家时专家直接回答。只问全局进度且记录充分时不唤醒其他 Bot，不启动项目工作。 |
| 项目没回信、遗漏一页、某仓有多个工作树 | 登记项目逐项对账，未覆盖项可见，一仓只计一次。补到旧回信后不覆盖更新的状态。 |
| 两仓各自通过，联合验证未跑 | 总管保留两项有效结论并说明缺口，不宣布可以一起交付。换一个提交后只复核受影响的证据。 |
| [P09 仅评审与 P04 修复](../../scripts/pilot_cases.py#L40-L52) | 离线跑过[两个原始样例](../../scripts/pilot_cases.py#L156-L182)，各 1 项测试通过，输入等于上限却都返回空列表。P09 只报告缺陷，P04 才允许修复。[worker 回报成功仍可包含技术失败](https://github.com/stablyai/orca/blob/v1.4.314/src/cli/skills/guides/orchestration.md#L173-L181)。 |
| [例行返修与改变需求](../workflow/pilot-acceptance.md#human-attention) | 普通返修无需用户转交。改变约定先由总管提出一次具体问题，只暂停受影响的动作。对照原会话、群和收件箱检查漏送与多余提醒。 |

目前已核实本机清单、只读汇总和离线样例。真实的群聊路由、跨 Bot 回信、项目接管、联合验证及自动通知仍待试点。
