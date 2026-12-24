# MC 垂直能力开发

**MC 垂直能力开发**是围绕一个既有 MC，逐项补齐其定义要求的计算能力。缺少求解路径时补充实现，计算结果有误时修正方法，已有实现缺少验证证据时优先补测。

## 01　VAR–FAM 能力矩阵与正交稀疏抽样

**行 · variant**　按 MC 定义列全单层能力分支。输入可区分且计算路径或独验要求不同，才新增分支。

**列 · family**　从该 MC 的材料族树中选取代表材料族。行列交点 **cell** 记录该分支在该族的验证状态。

**MC-27｜CALPHAD 平衡相图计算**　按独立组元数划分 5 个 variant，节选 4 个 family。状态取自首批 A 级抽样记录（候选摘要 b6f43fbd），符号标示本例的抽样设计。

| **variant ↓ / family →** | **单质** | **钛合金** | **铝合金** | **钢铁** |
|---|---|---|---|---|
| **B01 纯组元** | done | non-existing | non-existing | non-existing |
| **B02 二元** | non-existing | **● done** | **● done** | **● done** |
| **B03 三元** | non-existing | done | **● done** | **◎ undone** |
| **B04 四元** | non-existing | done | **● done** | undone |
| **B05 五元及以上** | non-existing | undone | **● done** | undone |

**● 首轮采样点　◎ 迁移验证点**　符号表示优先级，独立于验收状态。

**done** 同版样本通过独审　　**undone** 缺实现或证据　　**non-existing** 经独审确认定义不适用

**正交稀疏抽样（orthogonal sparse cell sampling）**　V 个分支与 F 个材料族形成 V × F 个 cell。两者各翻倍，逐格开发的任务量就增至四倍。优先选[《材料计算 SKU 全景图》](https://dptechnology.feishu.cn/wiki/YZTIwFsxPiUngzkHIlPcBetSnFg)中的高频缺口。以 B02 的 Al–Si 为起点，沿行换成 Ti–V、Fe–C，沿铝合金列从二元扩至五元及以上。两线共选 3 + 4 − 1 = 6 格。

**组合复用（hybrid）**　**◎ B03 × 钢铁** 可借用同行 Al–Cu–Ni 的三元平衡求解流程，结合上方 Fe–C 的钢铁输入处理。需另核数据库对目标体系的覆盖，并验证相分数与元素守恒。通过后沿用共用指令。

## 02　双模型协作与单元迭代

**smart model** 为每个入选 cell 设计 2–3 道简单题，明确通过判据。**diligent model（DP models）** 先试已有方法，再根据公开反馈修复并重测，直至题组通过。

![smart model 出题和定位失败，diligent model 组合 variant 与 family 规则反复试解，快测通过后独立复验](workflow/cell-iteration.svg)

快测通过后，由独立评审者用未见题复验。相邻 cell 的结果不能替代本格证据。

## 03　Q card 难度分级、题源与方法蒸馏

按求解所需的判断划分难度。同一来源可以提供两类题，计算耗时不决定题型。

| **题型** | **判定依据** | **可用题源** | **用途** |
|---|---|---|---|
| **简单题** | 方法已定，单项判据可定位错误 | smart model 自拟题、开发者指定的单项题、公开回归题 | 验证基本功能、边界和换样 |
| **难题** | 需辨别方法适用性、联立约束或诊断失效原因 | Harbor Q card、PawCat-derived Q card、自拟或指定的综合题 | 提炼可复用的方法，验证跨题迁移 |

**方法蒸馏**　用难题暴露共用方法的局限。由 smart model 给出可复算的解法和反例，再提炼适用条件、计算步骤与自检方法。新的 DP 会话只凭这些规则解不同来源的新题。迁移通过独审后，将规则写入 MC 的共用 skill。

**题源隔离**　仅使用获准用于开发的题目。保留原题号与衍生关系。参与蒸馏或调试的同源题退出独立留出集。

## 04　版本验收与交付分级

稀疏抽样只决定开发顺序。整版按 **variant 及适用条件组合** 验收，不按 cell 通过率计。

**A 级**　非重计算部分全部通过独审，列明暂缓项。无需通过 Harbor 真实需求题。

**B 级**　同版补齐适用的重计算与物理验证，另通过隔离的 Harbor 真实需求题、正式六项验收和打包测试。发布另行授权。

通用开发流程见[《MC / MS 自动化开发与验收》](https://dptechnology.feishu.cn/wiki/NlUEwgrVJiOS6jkaAsMcswJnn6b)。

[下载 VAR–FAM 表格模板（CSV）](templates/VAR-FAM.csv)

[执行与验收清单（Markdown）](MC-VERTICAL-CHECKLIST.md)
