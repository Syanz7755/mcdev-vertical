# 如何准备并交接一轮 MC 开发

[首页](../README.md) · [开发流程](MC-VERTICAL-WORKFLOW.md) · [执行与验收清单](MC-VERTICAL-CHECKLIST.md) · [技能目录](../skills/)

**脚本只做离线预检。** Agent 需要阅读材料、提出方案、跟踪异常，负责人决定范围与授权。实际运行、回收与独审使用团队自己的环境。

## 主契约

计划、QCard、执行回执、反馈、蒸馏经验、证据和交接统一使用 [`docs/contracts/README.md`](contracts/README.md) 的 `mcdev-contract/1` 外壳。契约只固定稳定核心字段，模型、算力、并发、平台和团队偏好由 Agent 询问开发者后写入本地 `payload` 或 `extensions`。未知字段必须保留，新增字段优先采用兼容性加法。

```sh
python preview.py contract-check docs/contracts/example-contract.json
```

契约校验只检查结构，不授予执行权限，也不判断科学结论。运行产物留在 `.mcdev/`，契约只引用相对路径和摘要，便于你独立更新项目代码与 QCard 集合。

```mermaid
flowchart TD
    A["负责人提供起点、目标和限制"] --> B["脚本核对声明、摘要和配置"]
    B -->|缺项或冲突| A
    B -->|预检通过| C["Agent 核验材料并拟定任务"]
    C --> D{"负责人批准计划？"}
    D -->|调整| A
    D -->|批准| E["唯一派单人启动首单"]
    E -->|有效回传| F["并行开发，随到随验"]
    E -->|状态不明| G["暂停派单，核对原单和费用"]
    F -->|中断| G
    G -->|首单已验证且仍获授权| F
    F --> H["独立复验，按版本交接"]
```

## 1　运行预检

在仓库根目录运行，使用带 SQLite 的 Python 3.10 或更高版本。先验证随仓库提供的清单。

```sh
python preview.py plan --session docs/example/session.json --snapshot docs/example/inputs.json
```

先读 `error`、`missing` 和 `conflicts`，修正后重跑。字段缺失时，部分跨字段检查尚未执行。若显示 `changed`，先查明内容或换行差异，再决定是否重新冻结版本。

**`preview_complete=true` 仅说明必填声明已填、文件摘要相符、已执行的配置检查未发现冲突。** 同一份文件可以被列入多个组，脚本不判断内容是否满足各组要求。Agent 须逐项查阅，记录依据和缺件。宿主实际加载与计算正确性要在授权环境另验。

`confirmed` 记录本轮字段是否显式填写且格式有效。`estimated_remote_cost=0` 仅反映预览不花费远端资源。`execution_authorized` 始终为 `false`。计划成功退出码为 0，缺项、冲突或输入错误为 2。`run` 不会启动作业，有效输入也返回 3。

## 2　准备自己的文件

在仓库根目录新建 `.mcdev/`。将 [inputs.json](example/inputs.json) 与 [session.json](example/session.json) 复制进去，替换教学内容。计划会回显配置，只写账号别名。密钥、私题、参考答案和敏感原件留在受控区域。

### 起始清单 inputs.json

设 `mode` 为 `project`，填写 `level`、三位不同的协调者、开发者、独审者，以及每个目标的 `member`、`host` 和 `start_version`。在清单目录内准备获准的只读副本。每组至少一个文件，`file` 相对清单，用正斜线，不含绝对路径或 `..`。

- `definition` 给出定义内的输入、输出与判据。`mapping` 关联原始需求、分支、材料抽样及适用条件，参照[覆盖规则](COVERAGE.md)和[记录模板](templates/coverage.json)。
- `baseline` 保存可还原的开工版本，分开保留原发布包与已有改动。`runtime` 记录宿主、环境、依赖、数据库、许可和预期加载位置。
- `public_tests` 只列公开题面与附件。`acceptance` 列参考方法、主量、单位、容差和失败条件。B 级另列 `release_plan`。

对照独立保管的核准原件，用文件原始字节计算 `sha256`。将下列路径替换为相应副本，逐项填入清单后检查。

```sh
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('.mcdev/materials/definition.md').read_bytes()).hexdigest())"
python preview.py preflight .mcdev/inputs.json
```

### 本轮配置 session.json

将 `batch` 从教学专用的 `toy-only` 换成新编号。用 `python preview.py questions` 查看 `answers` 的字段与类型。逐组填写，显式的 `false`、空列表或 0 与未答不同。

- `task`　成员、宿主、起始版、目标、预期行为、正整数优先级与 A/B 目标。版本、成员、宿主和等级须与清单一致。
- `roles`　三位责任人与清单一致。另定唯一派单人、共享文件写入人、子代理和接管权限。独审者不得参与实现、接管或共享写入。
- `models`　供应商、四种职责各用的模型或 `human`、`disabled`，显式指定允许、禁用和替代规则。
- `resources`　选择 `disabled`、`local` 或 `remote`，填写账号别名、沙箱数、每箱会话数、API 在途上限和重计算许可。三种容量分别限制。
- `budget`　币种、按最小货币单位计的整数总额和预留、令牌与重试上限、含时区的未来截止时间、超限 `stop`。预留不得超过总额。
- `permissions`　可读、可写、可外发的相对路径和私题区。外发限可读范围，私题区与写入和外发目录分离。规则修改、提交、推送、产品发布与工具发布分开确认。

可选偏好按本轮 `preferences`、项目 `preferences`、[仓库默认值](../src/mcdev/defaults.json)的顺序取值。用 `python preview.py defaults` 查默认值。项目文件 `.mcdev/project.json` 只接受 `preferences`，放团队共用的题源、执行偏好或复查间隔。使用时在 `plan` 或 `ask` 后追加 `--project .mcdev/project.json`。偏好不能扩大本轮授权。

```sh
python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json
```

将 `plan` 换为 `ask` 可逐组补填缺失或无效字段。按提示输入 JSON 对象，空行跳过，回答不自动保存。更新本轮文件再运行 `plan`，检查各字段的 `source`。将 `plan_sha256` 连同清单、审批范围和截止时间独立留存。变更后重新对照授权。

## 3　交给 Agent

把方括号替换成实际内容。第一段仅供只读准备，后续各段用于团队已接入执行环境的 Agent。`python preview.py init` 和 `python preview.py init --undo` 仅预览项目规则差异，是否写入 `AGENTS.md` 由负责人另行决定。

**准备计划**

> 请读 [技能目录](../skills/)、[验收清单](MC-VERTICAL-CHECKLIST.md) 和 [本轮输入路径]，只读核对 [MS 和 MC] 的起始版与 [目标]。逐项说明定义要求、现有实现、证据和最小失败测试。缺实现沿用已有分支号，缺证据先补测。列出需要我确认的缺项、冲突、预算和数据边界。不要改产品、外发或启动作业。

**批准后启动**

> 按 [批准记录及计划摘要] 核实权限与预算，从 MS 确认实际加载的代码和参数。为每项任务记录只读输入、互斥写域、交付文件、外发范围、通过条件和责任人。由唯一派单人先发一单，确认真实模型、有效回传和费用后再放量。按有效返回吞吐调节并发，公开兼容任务才复用沙箱，私题和对照两组分别隔离。到期前收齐输出和日志，核对清单再释放。

**返工或接管**

> 复核 [任务号] 的首次失败，先排除输入、环境和参考解问题。只回传公开失败现象，优先由开发者自修。同类错误持续时先检查接口和任务拆分。仅在获准且有余量时指导或接管，分开记录初版、自修、指导与接管人。修改后冻结新版，安排未参与实现的人独审，隔离参考答案与同源留出题。

**中断后恢复**

> 暂停新增派单。按 [原任务号和回执位置] 核对远端状态、回收文件、摘要、费用及未结预留。状态不明先查原单，仍运行就重连，缺件先回收，禁止盲重派。已过期、超限或范围改变时停止并报告。确认原单终态、剩余额度与重试授权后只补缺失步骤，记录结算和下一次检查时间。

## 4　交接下一轮

按[验收清单](MC-VERTICAL-CHECKLIST.md)分别记录同版 A 已完成、A 未完成、B 新增已完成、B 未完成及证据。缺 Harbor 实测时写“真实需求未验证”。未经授权写回的成果标为批次候选。获准写回后，从 MS 复核加载摘要，复跑受影响成员。

成员内只留按需阅读的 [EXTEND.md 模板](templates/EXTEND.md)所列维护信息。题库、变更和私有证据分存。下一轮从维护说明、实际加载版本与上次独审范围开始。

## 离线演练与自检

用 `python preview.py demo --report demo.html` 生成教学对照报告，目标须为新文件。演练使用内置数据和模拟调度，不读取你的 MC，也不证明真实对照有效。维护者可查[调度说明](../src/mcdev/scheduling/README.md)和[证据核验说明](../src/mcdev/evidence/README.md)，将 `PYTHONPATH` 设为 `src` 后运行 `python -B -m unittest discover -s tests`。
