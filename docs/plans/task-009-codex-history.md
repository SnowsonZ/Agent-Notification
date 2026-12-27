---
task: T009
class: K5
risk: R3
designer: codex
size: medium
architecture: true
spec_refs: [CH1, CH2]
budget:
  wall_clock_min: 60
  ci_rounds: 3
  retries: 2
  tokens: null
rollback: revert 本次 CLI 及文档变更
---

# 任务：按 Codex 原生元数据定位历史会话

来源为 2026-12-14 Agent Home 工作管理适配。收件箱旧快照可能缺少已压缩的历史会话。

## 目标终态

可通过原生 ID 或关键词只读查询本机 Codex 元数据，结果与通知状态分离。

## 非目标与禁止动作

不改通知、绑定、账户或真实数据库。禁止解压会话、读取正文、修改已有测试和判定器、推送或发布。

## 前置条件

开发运行时可用，Git 守卫已安装。隔离夹具验证，不依赖真实会话。

## 验收

| 编号 | 验收内容 | 证据类型 | 覆盖（测试名或验证步骤） |
|---|---|---|---|
| 新增:docs/specs/unified-inbox.md#CH1 | 仅按稳定 ID 定位并限制输出 | 单测 | `test_codex_history.CodexHistoryTests.test_exact` |
| 新增:docs/specs/unified-inbox.md#CH2 | 按关键词查询，区分无结果和不可用 | 单测 | `test_codex_history.CodexHistoryTests.test_query` |

## 步骤与提交顺序

1. 在 `docs/specs/unified-inbox.md` 定义 CH1、CH2，在 `tests/test_codex_history.py` 覆盖隔离数据。
2. 在 `bin/session-manager`、`scripts/codex_history.py` 实现查询并同步 `README.zh-CN.md` 和 `README.md`。运行 `bin/verify --full`。

## 参考

[统一收件箱](../specs/unified-inbox.md)

## 交付要求

保留本地更改，不提交。先跑目标用例，再跑完整验证，明确真实导航未验证。

## 升级包

原生库结构变化时报告缺失能力，不猜测来源。
