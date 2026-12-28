---
name: mcdev-preview
description: 启动、恢复或预检已有 MC 的扩展计划时使用。仅做离线核对，识别缺项、冲突和下一步所需的分工。
metadata:
  version: "0.2.0-dev"
---

# 准备本轮计划

先读[使用说明](../../docs/USAGE.md)和[开放主契约](../mcdev-contract/SKILL.md)。项目技能是给 Agent 的工作规则。离线工具不执行开发、调用模型、申请资源或签署。

1. 新建任务先核对所属 MS、目标 MC、起始版本和能力缺口。恢复任务先读成员的 `EXTEND.md`、上次签署范围和未结记录。实际加载版本不清时列出候选，不能沿用旧结论。
2. 在仓库根目录用 `python preview.py defaults` 和 `python preview.py questions` 查看默认偏好与必答字段。集中询问任务、分工、模型、资源、预算期限、数据权限中缺失或冲突的部分。显式禁用与未回答分开。示例、历史设置和默认偏好不授予权限。
3. 有本轮文件时用 `python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json`。项目偏好可加 `--project .mcdev/project.json`。仅核对声明、摘要和部分冲突。即使 `preview_complete=true`，也要逐份检查内容、实际入口和依赖。同一文件可支撑多项声明，逐项核实。不得把私题或密钥写入会回显的配置。
4. 向负责人交回版本、目标、计划摘要、来源、缺项、预期消耗和停止条件。确认谁能派单、谁写共享文件、谁独审。独审者不得参与实现或接管。范围变化时复核受影响的授权。
5. 将计划、配置和交接写成契约文档。只要求稳定核心字段，本地适配放入 `payload` 或 `extensions`，保留未理解的扩展。

## 按需转交

- 只读分析定义、SKU 和实装差距，转[能力划分](../mcdev-coverage/SKILL.md)。
- 团队另有获批环境时，按[开发与返工](../mcdev-development/SKILL.md)推进。远端任务另看[调度与回收](../mcdev-dispatch/SKILL.md)。
- 已有候选转[独立验收](../mcdev-acceptance/SKILL.md)。同题实验用[配对核验](../baseline-check/SKILL.md)，仅排版用[对照报告](../baseline-comparison-report/SKILL.md)。

`execution_authorized=false` 始终有效。预检完成只交计划，不能把 `run` 当作执行入口。
