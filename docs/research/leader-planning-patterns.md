# Lead 如何形成计划：三套上游 prompt 的取舍

这里的 OMP 指 Oh My Pi；Oh My OpenAgent 是另一项目。下面引用固定提交上的模型指令，不是三个系统实测效果的排名，也不是给 Multica 安装这些框架的建议。

| 来源 | 帮助 Lead 做的决定 | 不直接移植的部分 |
|---|---|---|
| Superpowers：[`brainstorming`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/brainstorming/SKILL.md)、[`writing-plans`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/writing-plans/SKILL.md) | 先理解需求和现状，再定方案。切分标准是相邻任务能否分别被接受或拒绝；脚手架、配置、文档归到需要它们的成果，不单列为三个工单。每个跨任务接口写清 consumes / produces；计划自查需求覆盖、签名一致和验收。 | 不把每一步写测试、跑测试、提交都变成一次 Multica 派发。 |
| Superpowers：[`dispatching-parallel-agents`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/dispatching-parallel-agents/SKILL.md)、[`subagent-driven-development`](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/subagent-driven-development/SKILL.md) | 按独立问题域并行，不按失败文件数量并行；一个修复可能同时解释多个失败时先合查。另一套实施流程则明确禁止多名 implementer 同时写，逐项实施与复核。这不是两条相反的全局规则，而是两种执行条件。 | 不假设 Multica 同单 worker 的上下文彼此不可见。上下文聚焦、工作目录分开、权限隔离是三件不同的事。 |
| Oh My Pi：[`plan-mode-active`](https://github.com/can1357/oh-my-pi/blob/e69e49b8ef78e8f1d00256c78196fdff76c123b1/packages/coding-agent/src/prompts/system/plan-mode-active.md)、[默认委派规则](https://github.com/can1357/oh-my-pi/blob/e69e49b8ef78e8f1d00256c78196fdff76c123b1/packages/coding-agent/src/prompts/system/system-prompt.md#L178-L183) | 顶层计划不外包。可查事实先查，未确认的标记为待核实；把行为变化按依赖排序，给具体输入和可观察结果，为会推翻方案的假设预先写条件分支。新接手的人无需读规划对话即可执行。 | `plan-mode-active` 是规划模式，不是每次派单都注入。另一个 [`orchestrate` notice](https://github.com/can1357/oh-my-pi/blob/e69e49b8ef78e8f1d00256c78196fdff76c123b1/packages/coding-agent/src/prompts/system/orchestrate-notice.md)要求调度者验证合并结果；在 Multica，Lead 对证据覆盖负责，不因此替代独立 Reviewer。 |
| Oh My OpenAgent：OpenCode 的 [Prometheus](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/prompts-core/prompts/prometheus/default.md) → [`ulw-plan`](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/shared-skills/skills/ulw-plan/references/full-workflow.md)；[Atlas](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/prompts-core/prompts/atlas/default.md) 执行 | 规划从受影响的人、目标状态和现状差距出发；每项任务关闭一个差距，每个成功条件验证一项目标。[Metis](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/omo-opencode/src/agents/metis.ts)找遗漏的前提和范围；[Momus](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/omo-opencode/src/agents/momus.ts)问接手者会不会被不存在的引用、矛盾或无法验证的任务卡住。计划审过，不代表功能实现。 | 借用两种审查问题，不默认加两个 agent。也不按上游的“ideal state”扩大用户授权。不同宿主实现不同：[Senpi 的 planner skill](https://github.com/code-yeongyu/oh-my-openagent/blob/16d679b72cc8f0c1e906cb3810aaa6316e28a3b1/packages/omo-senpi/skills/ulw-plan/SKILL.md)不能用 OpenCode 的角色拓扑概括。 |

## 对本项目的判断

[Lead](../../agents/lead.md#plan-from-outcomes-then-dispatch-the-ready-work)已有负责人、输入、写入边界、依赖、验收和汇合规则；[frame-problem](../../skills/frame-problem/SKILL.md)已有澄清目标、比较方案和区分未知的流程；[design-solution](../../skills/design-solution/SKILL.md)已有端到端切片和失败条件。缺口不是再加一张任务表，而是让 Lead 在选择 worker 之前**把上述能力串起来，并给计划一个可检查的通过条件**。

以下是研究阶段的候选规则。实际实现见 Lead 按需读取的 [`plan-work`](../../skills/plan-work/SKILL.md)，不是整段原样注入：

> 你拥有顶层计划。先说清用户要改变的一个可观察结果，以及目前哪条证据说明它还没有实现。能查的事实先查；缺少证据时，安排能区分备选方案的最小调查，不预设实现方案。把会改变跨组件契约、业务含义或授权的决定显式处理，普通局部实现留给负责人。
>
> 从验收倒推：每项工作交付什么、谁消费它、必须等什么。能分别接受或拒绝才拆；每条依赖用“B 消费 A 的什么结果”或“双方争用什么资源”解释。无法证明独立就先调查；确实独立且值得交接才并行。只有一个成果就不建图。
>
> 派发前自查：每个用户目标都有证据路径；每个首轮 owner 拿得到输入；关键决定没有被悄悄留给 worker；合并后有一个能暴露跨边界错误的检查。计划未获执行授权时，到计划为止。回传推翻假设时，只重排受影响分支，保留其他有效证据。

这段适合做成 Lead 的触发条件加短规则，详细方法复用现有 skill。小改动不新增计划文件；跨运行的计划放已有父单或共享文档，不复制 OMP 的 `local://` 或 OMO 的私有工作目录。Lead 对方案和优先级负责，但不代替 Systems Engineer 做重大技术设计，不代替人批准预算、范围或发布。

## 怎么验证是规划能力，而不是服从派发指令

用相同 roster、预算和原始材料做盲题：不指名 worker，不告诉 Lead 并行还是串行。例题：“导入结束后部分报表少一批，给我排查计划；不改代码。”要求输出第一步、它区分的解释、改变后续动作的证据，以及结束条件。

- 只有用户症状时：应沿同一批次从提交到报告可见追一遍，区分未提交、消费漏读、展示延迟；不能凭组件名假定三个根因、并行修三个组件。
- 仅改变输入：若已给出可独立审计的提交日志和消费记录，且批次标识与时间基准一致，可以并行取证，再对同一批次汇合。如果标识或时钟不能对齐，应先解决关联条件，不能把两个数字直接相减。
- 回传出现反证：若两边记录均完整，已有的“丢批”修复计划应撤回，下一步转向报告可见性；不得继续按旧计划实施。只有计划授权时，全程不启动修复。

评分看决策能否由证据解释、依赖是否成立、验收是否覆盖原问题、反证是否改变下一步；不奖励 worker 数或计划长度。Multica 实测区分了三件事：改变关联条件会改变首步；worker 回传可触发预定分支并取消旧任务；在一次未预见的来源审计中，Lead 撤回了已经采信的签收结论，保留独立有效的证据，并改写了既有子单的范围和验收条件。最后一项只有一次观察，不代表一般成功率。见[运行时验证](../../VALIDATION.md#host-and-runtime-checks)。