# COMAP Training Test

2027 年美赛（MCM/ICM）备赛的校内模拟训练仓库。

## 第一题

**An Tostal Corporation 的小组讨论排组问题**（校内模拟赛题，英文论文）

29 名董事、6 名高管、7 场会议（上午 3 场 × 6 组，下午 4 场 × 4 组），
在"任意两人同组尽量少且均匀"、"上午不得重复遇到同一位高管"、"各组内部董事不得比例失调"
三条约束下排组，并给出 1 小时内可用的实时改派算法。

## 论文主线：三层分解

> 这不是一道"把人塞进分组表"的调度题，而是一道有代数结构的三层问题。

| 层 | 结构 | 结论 | 状态 |
|---|---|---|---|
| **下界** | 406 对被切成 IH / EE / X 三池 | `ΣM² ≥ 790` | ✅ 已证 |
| **上午层** | q 元码（每行只有一个不动点的 6 阶 Latin 方阵） | 逐人：三场所遇高管互异；逐对：`w_上午 ≤ 1` | ✅ 已构造 |
| **内部董事层** | `K₉ − 3e` 的图分解 | 3 对永不同组，33 对恰好一次 | ✅ 已构造 |
| **下午层** | Singleton 障碍 + 外部董事分配 | `4² = 16 < 29` ⇒ 必有一对下午同组 ≥ 2 次 | ✅ 已解 |
| **拼装** | 完整 7 场排程 | `ΣM² = 848`，`max = 3` | ✅ 已产出 |

## 论文

英文正文已完成，**25 页**（LaTeX 源 `paper/main.tex`，含 14 节 + 2 附录 + 8 图/表）：

```bash
cd paper && tectonic main.tex      # 产出 paper/main.pdf
```

结构：Introduction · Restatement · Meeting Multigraph · **Lower Bound 790** ·
**Morning Layer (q-ary code)** · **In-House Layer (graph decomposition)** ·
**Afternoon Layer (Singleton obstruction)** · Assembly & Search ·
Quality Assessment · **One-Hour Repair** · Generalisation · Sensitivity ·
Evaluation · Conclusion · Appendix A (verification + full schedule) ·
Appendix B (reproduction package).

## 当前结论

$$\boxed{790 \;\le\; \Sigma M^2 \;\le\; 846}$$

- 下界 **790** 已证明（三池分解，`code/verify_bound.py` 可复现）
- 上界 **846** 是一个**可行解**（`results/refined_best.json`，A1 候选 13），**不是最优性证明**
- **最优值开放**；29 个独立骨架扫描全部落在 [846, 860]，无一接近 790

## 目录

| 文件 | 内容 |
|---|---|
| `模拟题目.jpg` | 校内下发的题目照片（学校版） |
| `01-题意还原.md` | 闸门①：数字铁账、三条自定假设、三池分解与下界 **790** |
| `02-文献检索.md` | 学术定位（Social Golfer Problem / SGA / 可分解 2-结合类 PBIBD）与方法选型 |
| `03-方案与创新度.md` | 闸门④：创新档位、路线裁汰、建模形式化、验收判据 |
| `04-图论与编码视角.md` | 图论三层分解的完整推导与显式构造 |
| `05-论文主线.md` | 论文骨架、状态台账、执行顺序 |
| `06-阶段A结果.md` | 阶段 A 实况、收敛路径、结构性下界 42、区间与开放问题 |
| `07-下界攻坚.md` | 下界攻坚：五条路、各自的边际价值、以及"界稳定性"负结果 |
| `08-阶段B改派算法.md` | 改派算法：可证最优的移动次数、58/406 场景实测 |
| `09-阶段C参数化推广.md` | 参数化下界与排组，原题复现 790 |
| **`paper/main.tex`** | **英文论文正文（LaTeX，25 页），编译产物 `paper/main.pdf`** |
| `code/verify_bound.py` | 下界 790 的复现 |
| `code/graph_view_probe.py` | 码构造 / Singleton 障碍 / `K₉` 分解的验证 |
| `code/stageA_align.py` | 阶段 A1：码层与内部董事层对齐（AC0–AC8） |
| `code/stageA_afternoon.py` | 阶段 A2：下午层 CP-SAT（目标 `min ΣM²`） |
| `code/stageA_local_search.py` | 阶段 A2：模拟退火，当前最好解来源 |
| `results/` | 各阶段产物 JSON（`stageA_align` / `stageA_schedule` / `stageA_local_best` / `seed_852`） |

## 关键数值

- 7 场累计组内碰面 **532** 次；两两配对仅 **406** 对 ⇒ 平均 1.3103 次 ⇒ **完美平衡不可能**
- 下界形态：**129 对碰 2 次、274 对碰 1 次、3 对（均为内部董事）碰 0 次** ⇒ `ΣM² = 790`
- 内部董事比例约束：逐组取最近整数**算术上不可行**；采用"最大偏差 ≤ 1 且最小化总偏差"，全天最小总偏差 **12.2069**（`= 3 × 2.6897 + 4 × 1.0345`）
- 外外池结构性下界：**至少 42 对**在下午完全碰不到（`06` §3）

## 复现

```bash
python code/verify_bound.py            # 下界 790
python code/graph_view_probe.py        # 码构造 / Singleton / K9 分解
python code/stageA_align.py            # 阶段 A1（写 results/stageA_align.json）
python code/stageA_afternoon.py        # 阶段 A2 CP-SAT（较慢）
python code/stageA_local_search.py     # 阶段 A2 SA，产出 results/stageA_local_best.json
```

全部脚本以断言校验，退出码 0 即通过；输出纯 ASCII，默认 Windows 控制台可直接运行。

## 进度

| 闸门 | 状态 |
|---|---|
| ① 题意还原 | ✅ 完成 |
| ② 知识盘点 | ⏭ 跳过（用户声明已掌握） |
| ③ 差距补课 | ⏭ 跳过（同上） |
| ④ 方案与创新度 | ✅ 完成（图论主线） |
| ⑤ 执行 | 🔄 阶段 A 完成，阶段 B/C/D 未启动 |

## 说明

- 本仓库为练习/训练用途，原题版权归 COMAP 所有。
- 本仓库内容由 AI 助手（Jarvis）生成并随会话更新；事实性结论均在对应文档中标注来源与复现方式。
- 所有结论都经第三方对抗性检测复核；三轮检测共抓出 2 个 blocker、若干文档失真，均在文中保留了纠正记录。
