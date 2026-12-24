# 如何准备一次 MC 扩展计划

[返回首页](../README.md) · [完整开发流程](MC-VERTICAL-WORKFLOW.md)

在仓库根目录运行命令。预检只读文件，检查版本、分工与配置是否一致。预检通过后，团队仍需在开发环境中验证宿主实际加载的代码和计算结果。

## 1　先读一份任务单

假设 MC-27 已能求解二元体系，要补上三元定温平衡。阅读[旧版行为](example/materials/baseline.md)、[公开题](example/materials/public_tests.md)和[通过条件](example/materials/acceptance.md)。三者分别回答旧版在哪里停下、新版需要解决什么、谁能独立确认答案。

```sh
python preview.py plan --session docs/example/session.json --snapshot docs/example/inputs.json
```

在输出末尾找 `missing` 和 `conflicts`。本例两项都为空，表示材料和回答相互吻合。示例未附数据库和求解器，不能据此断定三元分支已经实现。

## 2　换成自己的材料

在项目根下新建 `.mcdev/`，保留教学原件。将 [inputs.json](example/inputs.json) 和 [session.json](example/session.json) 复制到该目录。

**第一步，确定开工版本。** 在 inputs.json 中把 `mode` 改成 `project`，填写实际成员、所属 MS、版本和三位不同的负责人。在清单所在目录下存放本次核验所需的材料。每一组可列多个文件，路径使用相对清单的正斜杠路径。

|文件组|实际项目准备什么|
|---|---|
|[definition](example/materials/definition.md)|输入、输出和适用边界|
|[mapping](example/materials/mapping.md)|需求对应的计算分支、材料样本与工况|
|[baseline](example/materials/baseline.md)|开工版本的可恢复快照，包括尚未提交的修改。此处的 baseline 指版本起点|
|[public_tests](example/materials/public_tests.md)|开发者能看到的题面与附件，私题与参考答案另存|
|[acceptance](example/materials/acceptance.md)|独立参考方法、单位、容差与失败条件|
|[runtime](example/materials/runtime.md)|求解器、数据库、环境、授权范围和实际加载位置|

B 级还要在 `inputs` 中增列 `release_plan` 文件组。每个文件的 `sha256` 取自核准原件。以 `.mcdev/materials/definition.md` 为例，在仓库根目录运行下列命令得到摘要。

```sh
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('.mcdev/materials/definition.md').read_bytes()).hexdigest())"
python preview.py preflight .mcdev/inputs.json
```

**第二步，填写本轮回答。** 在 session.json 中将保留的教学批次名 `toy-only` 换成自己的编号。按本轮实际情况重新填写下列六组信息。成员、宿主、起始版本、等级和角色应与 inputs.json 一致。示例中的零预算和禁用设置没有授予任何执行权限。

|必答组|开发者需指定|
|---|---|
|task|逐项填成员、宿主、起始版本、目标、预期行为、正整数优先级和本轮 A/B 目标|
|roles|子代理开关、协调者、开发者、独审者、唯一派单人、共享文件写入人及是否允许接管|
|models|供应商和四种职责的模型或 human、disabled，允许与禁用列表及替代开关|
|resources|disabled、local 或 remote，账号别名、沙箱上限、每箱会话、在途请求及重计算开关|
|budget|币种、整数最小货币单位限额与预留、令牌上限、重试上限、带时区的将来截止时间及超限 stop|
|permissions|可读写和可外发相对路径、私题区、规则修改、提交、推送、产品与工具各自发布许可|

**第三步，预览并核对。** 保持密钥、私题和敏感原始数据在计划之外。预览会回显填写的内容。

```sh
python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json
```

|看到的结果|下一步|
|---|---|
|`missing` 非空|补充列出的字段。也可将命令中的 `plan` 换成 `ask` 逐组试填 JSON，试填结果不会自动保存|
|`snapshot: role mismatch`|核对两个文件里的协调者、开发者和独审者|
|`changed`|比较文件与已确认的起点，包括换行差异。先查清变更再决定是否更新摘要|
|`preview_complete` 为真|核对生效偏好、任务范围、预算和角色，交给团队审批。此版本始终返回 `execution_authorized=false`|

## 3　可选操作

- 用 `python preview.py defaults` 查看默认偏好，`python preview.py questions` 查看六组字段。若团队有共享偏好，可额外传入 `--project .mcdev/project.json`。文件只接受 `preferences`，例如 `{"preferences":{"questions":{"development":"specified"}}}`。本轮偏好优先于项目偏好。
- 用 `python preview.py init` 预览给 Agent 的项目规则，`init --undo` 预览撤销差异。这两条命令都不会写入 AGENTS.md。
- 用 `python preview.py demo --report demo.html` 查看独立的均值函数教学演示。它展示修复前后差异和模拟调度，和上面的相图计划无关。报告仅写入新文件。
- 维护者可参阅[调度说明](../src/mcdev/scheduling/README.md)和[证据核验说明](../src/mcdev/evidence/README.md)。将 PYTHONPATH 设为 src 后，运行 `python -B -m unittest discover -s tests`。
