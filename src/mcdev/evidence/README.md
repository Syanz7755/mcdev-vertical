# 只读验收摘要与产物核验

本模块支持 A16 形状的 A 级签署记录。只读取指定目录，逐项核验文件原始字节，不导入候选代码，不执行旧作业，也不生成、修复或签署证据。运行环境为 Python 3.10 及以上，仅使用标准库。

## 离线演示

```python
from mcdev.evidence import demo
result = demo()
print(result["ok"])
```

演示在内存内构造三个场景，顶层 `ok` 为三个实际结果与预期一致。单个场景按下表解释。

|场景|summary_accepted|nested_match|ok|
|---|---|---|---|
|原始合成记录|true|true|true|
|只改报告|true|false|false|
|再改回执|false|null|false|

## 核验自己的离线快照

```python
from mcdev.evidence import verify
outcome = verify(snapshot, "MC-99", ledger="coordinator/verified-A16.json",
                 ledger_sha256=trusted_ledger_digest,
                 expected_solver=trusted_solver_digest)
```

- `snapshot` 指向完整、静止、只读的批次根目录。账本摘要须来自独立保管的可信记录。直接对待查账本现算摘要只能检查内部一致性，不能识别全套替换。已知候选时额外传入 `expected_solver`。
- 第一步核验账本的成员签署摘要、A/B 标志、求解入口、版本、回执、裁决与回放。通过后显示回执中的 `pending_B`。显式指定 `summary_only=True` 时只做这一步，`nested_match` 为 null 且 `ok` 仍为 false。
- 第二步读取回执的非空 `artifacts` 映射，按批次根逐文件核验 SHA-256。文件不存在或摘要失配均失败，`checked` 为尝试项数，`errors` 给出阶段、原因和按原 JSON 顺序从零开始的产物编号。绝对路径、父目录、符号链接与重解析点均拒绝。无需写权限。
- 此模块只检查已列明的文件。它不能证明证据清单穷尽、裁决者身份、物理结论、未列报告或 B 级可发布性。兼容最小示例的空裁决及回放对象时仅核对应摘要。历史其他格式需单独适配。不要在可能被并发替换的目录上使用本工具隔离不可信输入。
