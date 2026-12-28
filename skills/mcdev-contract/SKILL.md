---
name: mcdev-contract
description: 创建、读取、扩展或交接 MC 垂直开发契约时使用。保持核心字段稳定，保留未知字段。
metadata:
  version: "0.2.0-dev"
---

# 使用开放主契约

先读 [`docs/contracts/README.md`](../../docs/contracts/README.md) 和 schema。所有计划、QCard、执行、反馈、证据和交接文档使用 `mcdev-contract/1` 外壳。

1. 保留稳定核心字段 `schema`、`schema_version`、`kind`、`id`、`created_at`、`producer`、`compatibility`、`status` 和 `payload`。
2. 把本地模型、算力、并发、权限和平台配置放在 `payload` 或命名空间 `extensions`。Agent 先询问开发者，再写入本地 `.mcdev/`，不把这些值写成仓库默认要求。
3. QCard 用 `kind=qcard`，运行回执用 `kind=execution`，失败反馈用 `kind=feedback`，经验蒸馏用 `payload.distillation` 或 `instruction_blocks`。大文件只写相对路径、媒体类型、字节数和 SHA256。
4. 新字段只做向后兼容的加法。读取不理解的字段、`kind` 或扩展必须保留。破坏性变化提升主版本并提供迁移器。
5. 写回前运行 `python preview.py contract-check <contract.json>`。校验器只检查稳定外壳，不替 Agent 判断科学正确性、权限或是否允许执行。

契约有效不等于任务获批。授权、资源、私题、答案和发布仍由开发者与 Agent 按本轮配置决定。
