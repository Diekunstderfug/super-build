# 让 Orca 独立运行 Super Build 小队

**一次建立角色和协作规则，按运行平台选择协作技能。** Orca 使用本机 Super Build 源码、Orca CLI 和目标项目。名册、任务、回调、人工决定和历史全部留在 Orca。第一次组队看[多项目方案](../../docs/guides/orca-bots.md)。

## 共用框架

1. 用 [catalog.py](../../scripts/catalog.py) 选择专业角色、小队、必需与可选成员。常驻 Bot 的 `SOUL.md` 只定义长期职责、登记表位置和何时使用下列命令，不再维护成套角色副本。
2. [orca_brief.py](../../scripts/orca_brief.py) 调用 [prepare.py](../../scripts/prepare.py) 的同一组函数，合成共同契约、完整角色和适用的小队策略。保留角色原有方法、[team-memory](../../skills/team-memory/SKILL.md) 和 [check-host-resources](../../skills/check-host-resources/SKILL.md)，只将平台协作技能绑定到 [orca-collab](skills/orca-collab/SKILL.md)。它解释原有交接、复验、暂停、记忆、Advisor 和 RSI 规则如何在 Orca 上执行。
3. 用户目标和边界沿用[任务简报](../../templates/task.md)，跨仓依赖和联合验收沿用[工作包](../../templates/work-package.md)。真实状态放在原 Item，指向 Git 候选、实际检查和评审结论。常驻 Bot 负责连续跟进，任务选用的角色决定谁有资格做某项工作。

## 取得角色与小队指令

在 Super Build 根目录运行以下命令，或在其他目录使用脚本绝对路径。直接咨询只选角色，团队工作再指定 `--squad`。完整可选项见 `python3 -B scripts/orca_brief.py --help`。

| 工作 | 调用示例 |
| --- | --- |
| 统筹、单独规划 | `python3 -B scripts/orca_brief.py lead` |
| 研究和工程交叉 | `python3 -B scripts/orca_brief.py lead --squad research-engineering` |
| 开放研究中的论文评审 | `python3 -B scripts/orca_brief.py paper-reviewer --squad open-research` |
| 对照实验和工程干预 | `python3 -B scripts/orca_brief.py analyst --squad analytics-engineering` |
| 跨仓接口设计 | `python3 -B scripts/orca_brief.py systems-engineer --squad engineering-design` |
| 已授权实现后的独立评审 | `python3 -B scripts/orca_brief.py test-code-review-engineer --squad software-delivery` |
| 已授权的改进循环 | `python3 -B scripts/orca_brief.py lead --squad rsi-loop` |

交给本机 worker 时，传入适用简报或让它执行同一条查询命令，同时给出实际项目、候选、允许操作、停止条件与回传位置。读取方法原文，用各自目录解析相对引用。遵守目标仓库的 `AGENTS.md`、已有项目技能和测试环境。指令由当前工作树合成，不能代替实际工具和检查。访问受限时只传获准共享的必要材料，缺少必需证据就明确保留缺口。

## 只读汇总

把项目归属保存在一份私有 `team.local.toml`。用 Orca 已登记的准确路径和负责人名称。不保存凭据。下面是登记示例。

```toml
lead = "项目总管"

[[projects]]
path = "/work/importer"
owner = "业务负责人"

[[projects]]
path = "/work/reports"
owner = "分析负责人"
```

```sh
python3 -B scripts/orca_overview.py --config team.local.toml
python3 -B scripts/orca_overview.py --config team.local.toml --items
python3 -B scripts/orca_overview.py --config team.local.toml --owner 分析负责人 --items
```

命令使用 Orca 提供的 `ORCA_CLI_COMMAND` 或本机 Linux 的 `~/.orca/cli/bin/orca-ide`。默认只看项目和工作区。`--items` 另读负责人的原生 Item 状态。`--owner` 限制输出和负责人查询，不能隔离访问权限。工作区清单可能含会话预览，脚本只输出统计，不保存原始回执。

读取不全时保留已核实结果，报告未知项。没有记录不能证明没有工作。按已有 Item、版本和独立证据核实后再判断是否交付。仅需现状时不唤醒同事、不派工、不接管工作树。
