---
name: mcdev-preview
description: Prepare an offline MC development plan, review the six required answer groups and explain blocked execution.
metadata:
  version: "0.2.0-dev"
---

# MC 垂直开发预览

先阅读 README.md 的离线边界。使用 `python preview.py defaults` 和 `python preview.py questions`，识别本轮实际成员、宿主及起始版本。未指定起点时只列候选，禁止复制教学回答作为用户授权。

1. 从开发者提供的项目输入清单核对定义、材料树、SKU、版本、公开测试及验收要求。合法输入未覆盖时记缺口。区分改变计算路径的单层分支和按 MC 独立的开放材料树。只为确实改变算法、参数准备或验收的材料差异增加指令。
2. 使用 `python preview.py plan` 查看缺项。只问未答或冲突项，说明目标、人员、模型、资源、预算、数据授权六组信息。模型自拟功能题允许换样和合成输入，Harbor 真实需求仅用于发布前检查。保留同源组，调试题不能充当留出。
3. 协调者划出互斥写域和统一派单人，决定接管时机。实现人及参与接管者不得独审。本工具只能预览，不申请服务、不启动作业、不写入产品。缺依赖或缺证据时记录下一步。
4. 解释摘要、同题同条件对照、同版本证据与科学判断的区别。演示只使用合成数据，未生成 A 或 B 签署。不要把演示成本作为线上报价。
