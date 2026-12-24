# mcdev-vertical · MC 垂直能力开发

为扩展已有材料计算能力（MC）的开发者提供一套开发流程和离线预检工具。动手改代码前，先核对起始版本、要补的能力和验收分工。

**示范任务 · 把 MC-27 的二元定温平衡求解扩展到三元。** 假设旧入口只接受两种组元。新版要能在 700 K、1 bar 下求出 Al–Cu–Mg 的稳定相、相分数和各相组成。评审者还要核对元素守恒，并把 Mg 含量降到零，检查原有二元结果是否仍然正确。[查看测试题](docs/example/materials/public_tests.md) · [查看验收要求](docs/example/materials/acceptance.md)

## 先检查这份扩展计划

在仓库根目录运行，需带 SQLite 的 Python 3.10 或更高版本，无需安装依赖或配置账号。

```sh
python preview.py plan --session docs/example/session.json --snapshot docs/example/inputs.json
```

终端会列出[本轮任务与分工](docs/example/session.json)、[起始文件](docs/example/inputs.json)的校验结果，以及缺项 `missing` 和冲突 `conflicts`。

|示例输出|含义|
|---|---|
|`mode: synthetic`|这是为教学构造的任务|
|`preview_complete: true`|计划输入齐全，未发现配置冲突|
|`execution_authorized: false`|没有启动或授权任何计算|

**0.2.0-dev 仅支持离线预检和演示。** 示例未附热力学数据库或求解器。工具不会计算相平衡、修改 MC 或签署验收。

## 换成自己的 MC

新建 `.mcdev/`，把所需输入的只读副本放在该目录内，参考上面两个文件准备自己的计划。文件路径用正斜线，不能用 `../` 指向外部。

- `inputs.json`　把 `mode` 设为 `project`，写明 MC、所属插件（MS）和起始版本。列出能力定义、需求映射、起始代码、公开测试、验收要求和运行环境文件，附相对路径和摘要。B 级另需发布计划 `release_plan`。
- `session.json`　换用新批次名，写明目标、预期结果、分工、模型、资源、预算期限和数据权限。

```sh
python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json
```

参阅[配置说明](docs/USAGE.md)，或把下面这段发给能读取本仓库的 Agent。

> 请读 `skills/mcdev-preview/SKILL.md`，根据 [起始版本和路径] 为 [MS 中的 MC] 准备扩展 [目标] 的计划。只读检查输入，给出一道能暴露缺口的测试题和通过条件，集中列出仍需我确认的事项。不要改动产品、外发数据或启动作业。

## 团队如何完成开发

```mermaid
flowchart LR
  A["确认版本和缺口"] --> B["先定验收题"]
  B --> C["修改并固定候选版本"]
  C --> D{"独立复验通过？"}
  D -->|否| C
  D -->|是| E["按验证范围交付"]
```

团队在自己的开发环境中完成实现、回归、插件联调和同题对照。**A 级**须完成实现、全部适用的轻量回归、独立留出、结果与报告、适用的联调与对照，并通过独审。**B 级**还须通过适用的重计算、Harbor 真实需求和正式发布检查。

[完整开发流程与 MC-70 验证记录](docs/MC-VERTICAL-WORKFLOW.md) · [飞书版](https://dptechnology.feishu.cn/wiki/LJhrwnPhJi5Ar9kaSoycc8ztnah)
