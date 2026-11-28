#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
b2_lemma_yield.py — B2（三角形论证）的价值审计

要回答的唯一问题：**如果 B2 这个引理成立，能把下界从 790 抬到多少？**

背景：
  内外池（cross）Σa = 180 落在 180 对上（每场每内部董事 5 个外部 × 4 场 = 20，
  9 人合计 180；而内外配对一共 180 对）。所以
      N₀^A = N₂^A     （下午层面的 0 次数 = 2 次数）
  理想解（ΣM² = 790）要求 cross 的全部 M ∈ {1,2}，于是
      - a = 0 的配对必须在上午碰过  ⇒  z := N₀^A ≤ 上午 cross 次数 = 87
      - a = 2 的配对必须上午没碰过
      - a ≥ 3 一律不允许

  ⇒ **理想解的必要条件是 z ≤ 87。**
  若某个论证能证明 z ≥ 88，理想解就被否定。

三角形引理（B2）：
  若内部董事 i₁,i₂,i₃ 在某场共享外部块 B，且三人的 4 个块各自两两不交，
  则 B 必须在所有 4 场重复 ⇒ B 内 10 对外部董事 a = 4 ⇒ M ≥ 4。
  所以：**一块重复是不允许的 ⟹ 至少有一个三角形成员不是「块两两不交」。**

本脚本算三件事：
  (1) 三角形引理能推出多强的 z 下界？
  (2) 要否定理想解，需要多强的引理？
  (3) 当前 846 解的实测值是多少（r_i, z_i, O_i）？

运行： python code/b2_lemma_yield.py
"""

import itertools
import json
import os
import sys
try:                                      # 保证在 GBK 控制台下也不崩
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "results", "refined_best.json")
N_INH = 9
EXTERNALS = list(range(10, 30))


def main():
    with open(PATH, encoding="utf-8") as fh:
        J = json.load(fh)
    m2c = {int(k): v for k, v in J["member_to_codeword"].items()}
    after = [{int(k): v for k, v in day.items()} for day in J["afternoon_schedule"]]

    print("=" * 76)
    print("(3) 当前 846 解的实测")
    print("=" * 76)

    # 每位内部董事：上午 cross 接触集合、下午每场的 5 人外部块
    r_set = {}
    for i in range(1, N_INH + 1):
        r_set[i] = {e for e in EXTERNALS
                    if any(m2c[i][s] == m2c[e][s] for s in range(3))}
    print(f"{'i':>3} {'r_i':>4} {'z_i':>4} {'O_i':>4}   blocks overlap")
    tot_z = tot_O = 0
    a_count = {}
    for i in range(1, N_INH + 1):
        blocks = []
        for s in range(4):
            for k, mem in after[s].items():
                if i in mem:
                    blocks.append({e for e in mem if e > N_INH})
                    break
        assert len(blocks) == 4
        a = {e: sum(1 for b in blocks if e in b) for e in EXTERNALS}
        z_i = sum(1 for e in EXTERNALS if a[e] == 0)
        O_i = sum(v * (v - 1) // 2 for v in a.values())
        tot_z += z_i
        tot_O += O_i
        for v in a.values():
            a_count[v] = a_count.get(v, 0) + 1
        print(f"{i:>3} {len(r_set[i]):>4} {z_i:>4} {O_i:>4}   "
              f"{[sorted(b) for b in blocks]}")
    print()
    print(f"  Σ z_i = {tot_z}   （需要 ≤ 87 才可能达到理想解）")
    print(f"  Σ O_i = {tot_O}   （= 下午 a=2 的 cross 配对数 N₂^A）")
    print(f"  a 值分布（180 对）：{dict(sorted(a_count.items()))}")

    print()
    print("=" * 76)
    print("(1) 三角形引理能推出的 z 下界")
    print("=" * 76)
    print("""
  引理（严格形式）：
    若三角形三人 i₁,i₂,i₃ 在某场共享块 B，且三人的块各自两两不交，
    则 B 在 4 场里都出现 ⇒ B 内 10 对外部董事 a = 4。

  由此只能推出：**至少一个三角形成员「不是块两两不交」**，即 O ≥ 1。

  9 名内部董事中，能在三角形里出现的至多 9 人（4 个三角形 × 3 席 = 12 席，
  但成员可重复），所以至少 1 人 O ≥ 1：
        Σ O_i ≥ 1   ⇒   z ≥ 1
""")

    print("=" * 76)
    print("(2) 要否定理想解，需要多强的引理")
    print("=" * 76)
    print(f"""
  理想解要求 z ≤ 87（上午 cross 只有 87 次，每次最多盖掉 1 个下午零）。
  而 z = N₀^A = N₂^A = Σ_i O_i（在 a ≤ 2 的前提下）。

  所以需要证明：Σ_i O_i ≥ 88。

  上限估计：每位内部董事 Σ_e a_ie = 20，若 a ≤ 2，则
        #(a=2) ≤ 10  ⇒  O_i ≤ 10  ⇒  Σ O_i ≤ 90

  要否定理想解需要 Σ O_i ≥ 88，即 9 人平均 O_i ≥ 9.78 —— 几乎是最大值 10。
  而三角形引理只给 Σ O_i ≥ 1。

  差距：需要 > 87 倍于现有引理的强度。
""")

    print("=" * 76)
    print("(4) 结论")
    print("=" * 76)
    print(f"""
  B2 的引理成立，但**对下界毫无贡献**：
    引理给出  Σ O_i ≥ 1
    需要      Σ O_i ≥ 88
    当前解实测 Σ O_i = {tot_O}

  即便把三角形论证做到极致（每个三角形都强制 1 人 O ≥ 1，最多 4 人），
  也只能给 Σ O_i ≥ 4，离 88 差两个数量级。

  => **B2 这条路的上限价值为 0。不要投第二轮。**
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
