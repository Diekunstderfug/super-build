# ADR-5 受管小队统一使用成员直接交接

**已采纳** · 2026-12-19 · 适用于所有受管小队的创建、刷新、迁移和手工推送

## 决定

**每次推送小队配置都明确选择 `direct`（成员直接交接）。** 对已选小队，现有 `leader` 模式也要改为 `direct`。保留 Lead 身份和成员分工。未选中的小队不动。

原安装器会把界面里选好的 `direct` 视为偏差，下一次更新时改回「由队长派活」。同时，成员指令要求一律不点名同伴。两处都要改，才能让成员把已经明确的下一步交给同伴，减少 Lead 只做转交的轮次。

## 推送与核对

- [配置源](../../scripts/catalog.py)中的 `SQUAD_HANDOFF_MODE` 统一控制生成清单、安装预览、更新判定、写入和回读。`setup.py` 和 `install_multica.py` 共用这套配置。已符合目标且其余内容无变化时保持零写入。
- 手工部署时，`squad create` 仍需指定队长。创建后和每次更新时都用 [`squad update`](https://github.com/multica-ai/multica/blob/v0.17.0/server/cmd/multica/cmd_squad.go#L181-L208) 带 `--handoff-mode direct`。用 `squad get <id> --output json` 按小队 ID 核对 `handoff_mode` 为 `direct`，并确认 `leader_id`、指令与名册。遗漏或不一致时报告失败。只读预览和 `--doctor` 不修复远端。
- 此决定规定**已获授权的推送**应写入什么。修改仓库文件不会改变线上小队。

## 谁接下一步

[平台仍把首步交给 Lead](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/squad_briefing.go#L263-L277)。在本小队负责的同一张单上，如果下一步已授权、只有一个明确接手人，且没有工作流或在途任务接手，成员在结果中直接点名该同伴一次，随即退出。比如 Scout 找齐指定论文后交给 Paper Reviewer，或单一评审将已证实且可在原范围内修复的缺陷交还作者。

[成员简报](https://github.com/multica-ai/multica/blob/v0.17.0/server/internal/handler/squad_briefing.go#L514-L530)要求作者避免自行邀请别人评审自己的产物。候选由既定工作流或 Lead 安排独立复核。需要汇总多方结论、遇阻、越界、接手人不明或可交付时，无点名回复交回 Lead。平台因交接上限或失败退回时，Lead 先查实际运行和证据，避免再派一遍。

按 [ADR-4](0004-low-interruption.md) 评估用户实际收到的提醒。`direct` 控制成员回传后的路由，子单订阅与收件箱提醒仍由平台单独处理。保留用户约定的 PR 审阅和发布边界。验收见[交接场景](../workflow/pilot-acceptance.md#direct-handoff)。
