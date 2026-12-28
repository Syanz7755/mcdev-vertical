# MCDev 主契约

`mcdev-contract/1` 是 MC 垂直开发的开放交接契约。它统一稳定的文档外壳，不冻结本地资源、QCard 内容、模型配置或 Agent 的实现方式。

## 稳定核心

每份契约都保留 `schema`、`schema_version`、`kind`、`id`、`created_at`、`producer`、`compatibility`、`status` 和 `payload`。`kind` 可取 `project`、`task`、`qcard`、`execution`、`feedback`、`evidence`、`handoff` 或未来新增类型。读取方只依赖自己支持的字段。

## 开放扩展

- `payload` 由 `kind` 定义，可增添字段。
- `extensions` 保存命名空间扩展，例如 `extensions.my_team`。
- 顶层未知字段必须保留，不能因旧版读取或重写而丢失。
- 新增字段采用向后兼容的加法。破坏性变化提升主版本并提供迁移器。
- `compatibility.features` 声明可选能力。缺少可选能力时，Agent 应降级并记录原因。

## 交接语义

`qcard` 产生题面和评分引用，`execution` 记录实际运行，`feedback` 记录失败分类、观察和建议，`distillation` 可作为 feedback 的扩展写回 `EXTEND.md` 或 `instruction_block`。`evidence` 只保存相对路径、摘要和复核指针。原始题面、答案、密钥和大文件放在契约外。

## 版本策略

`1.x` 读取器必须接受新增字段和未知 `kind`，并保留未理解的内容。只要核心外壳有效，Agent 可以按能力询问本地配置并继续。无法满足 `compatibility.min_reader` 时，先报告不兼容，不静默执行。

## 校验

```sh
python preview.py contract-check docs/contracts/example-contract.json
```

模板见 `docs/templates/mcdev-contract.json`，机器可读 schema 见 `mcdev-contract.schema.json`。
