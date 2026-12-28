# mcdev-vertical

帮你盘点单项材料计算能力（MC）到底**缺什么、哪里算不对、哪些还没验证**的离线预检工具包。

> [!IMPORTANT]
> **当前版本 `0.2.0-dev` 只做离线预检和演练，不运行真实计算，也不授权执行。**

```mermaid
flowchart LR
    A["脚本查必填项与文件指纹"] --> B["Agent 查内容缺口"]
    B --> C{"负责人批准？"}
    C -->|退回修改| B
    C -->|批准| D["团队执行并独立评审"]
```

## 1. 先跑通示例

在仓库根目录运行。需要带 SQLite 的 Python 3.10 或更高版本，无需账号或额外依赖。

```sh
python tools/selfcheck.py
python preview.py plan --session docs/example/session.json --snapshot docs/example/inputs.json
```

自检打印 `OK: 8 skills and local links` 与 `OK: offline plan, execution guard, coverage query and demo report`，且预检输出中 `"preview_complete": true`（`"execution_authorized": false`），说明示例已跑通。

| 这代表什么 | 这不代表什么 |
| --- | --- |
| 必填项已填、所列文件摘要（SHA-256）相符、未发现已知配置冲突 | 不代表文件内容满足业务或科学要求 |
| 离线脚本与样例测试通过 | 不代表插件（MS）实际加载的是这一版，也不代表已授权执行 |

## 2. 换成你自己的 MC

1. **先让 Agent 帮你列缺项**（在本仓库根目录打开 Agent，复制发送）：

   ```text
   请按 AGENTS.md 核对我的 MC 起点和目标，先列出缺项与开发计划
   ```

2. **按说明补齐 `.mcdev/` 配置**：见[使用说明](docs/USAGE.md)（起始文件清单 `inputs.json` + 本轮配置 `session.json`）。
3. **运行预检**：

   ```sh
   python preview.py plan --session .mcdev/session.json --snapshot .mcdev/inputs.json
   ```

<details>
<summary>进入真实开发时，团队还需自行准备什么？</summary>

- MC / MS 起始包与运行环境
- 模型或人工执行者、报告器与独立评审（独审者不得参与实现或接管）
- 若需远端派单：另需平台接入与授权，详见[任务与回执模板](docs/templates/TASK.md)

</details>

## 下一步看哪里

- **配置参数 / 复制 Agent 提示词**：[docs/USAGE.md](docs/USAGE.md)
- **完整开发流程**：[docs/MC-VERTICAL-WORKFLOW.md](docs/MC-VERTICAL-WORKFLOW.md)（另有[飞书版](https://dptechnology.feishu.cn/wiki/LJhrwnPhJi5Ar9kaSoycc8ztnah)）
- **验收与覆盖记录**：[验收清单](docs/MC-VERTICAL-CHECKLIST.md) · [覆盖记录](docs/COVERAGE.md)
- **仓库自带技能**：[skills/README.md](skills/README.md)（随仓提供，无需全局安装）
- **可扩展主契约**：[`docs/contracts/`](docs/contracts/)（固定交接外壳，允许 Agent 按本地环境扩展 payload，不硬编码模型、算力或平台配置）
- **Agent 入口规则**：[AGENTS.md](AGENTS.md)
