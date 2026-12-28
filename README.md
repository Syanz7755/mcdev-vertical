# mcdev-vertical · MC 垂直能力开发

对照单项材料计算能力（MC）的定义，找出现有版本算不了、算不对或尚未验证的任务。**0.2.0-dev 只提供离线预检和演练。**

```mermaid
flowchart LR
    A["脚本核对声明和摘要"] --> B["Agent 核对内容与缺口"]
    B --> C{"负责人批准计划？"}
    C -->|退回| B
    C -->|批准| D["团队在开发环境执行并独审"]
```

[配置与 Agent 提示词](docs/USAGE.md) · [开发流程](docs/MC-VERTICAL-WORKFLOW.md) · [验收清单](docs/MC-VERTICAL-CHECKLIST.md) · [覆盖记录](docs/COVERAGE.md) · [技能](skills/) · [飞书版](https://dptechnology.feishu.cn/wiki/LJhrwnPhJi5Ar9kaSoycc8ztnah)

主契约见 [`docs/contracts/`](docs/contracts/)。它固定交接外壳，允许 Agent 按本地环境扩展 payload，不把模型、算力或平台配置硬编码进项目。

## 试用预检

在仓库根目录运行。需要带 SQLite 的 Python 3.10 或更高版本，无需账号或额外依赖。

```sh
python tools/selfcheck.py
python preview.py plan --session docs/example/session.json --snapshot docs/example/inputs.json
```

自检会核对 7 个技能及其引用、运行测试、查询样例矩阵并生成临时演示报告。

`preview_complete=true` 表示必填声明已填、所列文件摘要相符，脚本未发现已知配置冲突。**内容是否满足要求、插件（MS）实际加载哪一版，仍须核实。** 预检不授权执行。

## 换成自己的 MC

在克隆目录打开 Agent，发送「请按 [AGENTS.md](AGENTS.md) 核对我的 MC 起点和目标，先列出缺项与开发计划」。技能随仓库提供，无需全局安装。

真实开发由团队提供 MC/MS 起始包、运行环境、模型或人工执行者、报告器和独立评审。远端派单另需平台接入与授权，详见[任务与回执模板](docs/templates/TASK.md)。

按[使用说明](docs/USAGE.md)在 `.mcdev/` 准备起始文件清单和本轮配置，再运行以下命令。

```sh
python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json
```
