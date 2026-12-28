# 分支、材料与 SKU 怎样对上

按一个 MS、一个 MC、一版定义和一个候选版本保存一份索引。把[空白模板](templates/coverage.json)复制到 `.mcdev/coverage.json`，替换占位词。保留旧快照。需要预检时，把索引作为 `inputs.json` 的 `mapping` 文件并登记摘要。

```mermaid
flowchart LR
  D["定义内合法任务"] --> V["variant × 适用条件与目标"]
  V --> G["对照实际实现和独验记录"]
  G -->|合法任务未覆盖| R["登记缺口"]
  S["SKU 原词与需求"] --> P["选择代表 cell"]
  F["本 MC 的 family 树"] --> P
  V --> P
  P --> T["记录换样与独审证据"]
  T -.逐条核对判据.-> G
```

## 从 VAR–FAM 表到实测记录

[矩阵模板](templates/VAR-FAM.csv)以 variant 为行、family 为列。每个 cell 对应一个交点，可包含多条样本记录。按同一候选和约定范围汇总。整格经独审排除才填 `non-existing`，全部适用判据独审通过才填 `done`，其余填 `undone`。CSV 供人填写，脚本读取 JSON。完整矩阵是定义分母，不是逐格开发要求。

参考[选样与迁移方法](MC-VERTICAL-WORKFLOW.md)，先试同一行与同一列，再到交点验证组合。抽样顺序不改变分支验收范围。

## 先核边界，再选样

1. **定义**　填写 `ms`、`mc`、`definition`。按输入能否区分、计算路径或独验要求是否改变划分 `variants`。沿用已有的 `MC-xx-Bnn`。在 `path` 写明入口或缺口。只增字段时先检查是否属于可叠加目标。
2. **组合**　按分支冻结 `combinations`。每项列出同时生效的 `conditions` 与 `targets`，无附加条件或目标时填空数组。分别测单项和组合。以合法组合为分母，逐条核对实际计算链的输入、输出和独验判据。定义内漏项即使没有样本也须入缺口表。
3. **来源**　`sources` 保留 SKU 正文的 T 号、画板的 G 号、版本、原词、需求和取舍。其他来源用稳定编号。“材料领域”用于检索。材料类名归族，用途、形态和工况按需转为条件，具体成分归入实例。原文与本地拟选分开保存。
4. **材料**　每个 MC 单独维护 `families`。根的 `parent` 为 `null`，其余填本树的父键。说明分组的迁移价值。父子不互证、不重复计数。晶型或用途等交叉属性不强制挂入树。共用路径优先，新增差异指令要有触发条件、必要改动和失败反例。
5. **抽样**　`samples` 每行绑定一个分支、一个本地材料键、一个条件与目标组合和一份实例。同一分支、组合和实例只选一个统计层级，其他标签留作检索。重复来源合并到 `source_ids`，无外部来源用空数组。固定分支换材料，再固定材料族换分支。空格不自动生成任务。
6. **指令块**　`instruction_blocks` 绑定行指令、列指令或混合指令的 `scope`。每块至少列代表、边界、迁移和反例 sample，并记录触发条件、输入变换、算法路径、失败处理和版本摘要。迁移证据不足时不得声明 `instruction-covered`。

## 登记证据

`candidate_sha256` 在草案中可为 `null`。实测时填冻结候选清单的 SHA256。新候选另存一份，重新绑定定义、题集和证据。私有判据与留出内容保存在评审方，公开选路提示不得读取本索引。

| 抽样状态 | 何时可填 | 所需记录 |
|---|---|---|
| `undone` | 尚未满足全部判据 | `reason` 写明缺口或缺证。已有记录可标 `pending` 或 `failed` |
| `done` | 同版该样本全部判据通过独审 | 关联 `accepted` 的实测记录 |
| `non-existing` | 定义明确排除且通过独审 | `reason`、`excluded` 记录及定义条款 `clause` |

每条 `evidence` 写 `sample_id`、`reviewer`、`decision`、证据清单位置 `ref` 及其 `sha256`。除排除项外，另填同版 `candidate_sha256`。通过项还要填 `question`、`round`（字符串）、`input_sha256` 和 `output_sha256`。所有摘要用 64 位小写十六进制。原始记录保留实际工况、首次失败与复验过程，索引对应当前裁定。

维护 `C_direct`、`C_effective` 和 `K⊥`。前两者分别统计直接证据和直接证据加独立迁移覆盖，后者取 variant 轴、family 树层级和行列迁移比例的最小值。它们只用于开发规划，不能替代 A/B 验收或把未测 cell 改成 `done`。

当前正式能力门禁仍要求冻结条件网格的全量证据。`instruction_blocks` 在门禁扩展完成前只表示开发期迁移依据，报告必须同时列出直接证据、指令覆盖和未测缺口，不能把 `C_effective` 当作定义完整率。

## 从仓库根目录查询

```sh
python tools/coverage_index.py docs/templates/coverage.json --status undone
python tools/coverage_index.py .mcdev/coverage.json --sku T01
```

[只读查询脚本](../tools/coverage_index.py)可组合 `--mc`、`--variant`、`--family`、`--sku` 和 `--status`。按键精确匹配，材料族不自动展开后代。先检查全表引用、父链、组合和证据字段，再返回匹配样本。空结果只说明没有对应记录。

脚本不打开证据原件，也不判定覆盖完备性、独审身份或科学正确性。按[验收清单](MC-VERTICAL-CHECKLIST.md)核对原件，再判交付水平。写回时用[成员维护模板](templates/EXTEND.md)交接下一轮。
