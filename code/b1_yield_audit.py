#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
b1_yield_audit.py — B1（外外池结构约束）的价值审计

问题：只考虑外外池（EE，190 对），已知
    Σ a_p = 160                （下午 4 场 × 4 组 × C(5,2) = 160）
    Σ m_p = 72                 （上午的 EE 配对数）
    0 ≤ a_p ≤ 4, m_p ∈ {0,1}
    **Σ C(a_p, 2) ≥ 24**       （任意两场下午的公共细化至少贡献 4 对重复，6 个场次对）

松弛（即三池界用的）只用了 Σa = 160，给出 excess ≥ 84。
本脚本问：加上 Σ C(a_p,2) ≥ 24 之后，excess 的最小值是多少？

若最小值仍是 84 => B1 的边际价值为 0。

excess 的分解：
    M = a + m
    M² − M = a(a−1) + 2a·m
    所以  excess = 2·ΣC(a_p,2) + 2·Σ_{m_p=1} a_p

运行： python code/b1_yield_audit.py
"""

import itertools
import sys
try:                                      # 保证在 GBK 控制台下也不崩
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main():
    PAIRS = 190
    SUM_A = 160
    SUM_M = 72
    MIN_C = 24

    print(f"EE pool: {PAIRS} pairs, Sum a = {SUM_A}, Sum m = {SUM_M}, "
          f"Sum C(a,2) >= {MIN_C}")
    print()

    best = None
    best_cfg = None
    # 枚举 (N0,N1,N2,N3,N4)
    for N0 in range(PAIRS + 1):
        for N1 in range(PAIRS + 1 - N0):
            for N2 in range(PAIRS + 1 - N0 - N1):
                rem = PAIRS - N0 - N1 - N2
                for N3 in range(rem + 1):
                    N4 = rem - N3
                    if N1 + 2 * N2 + 3 * N3 + 4 * N4 != SUM_A:
                        continue
                    C = N2 + 3 * N3 + 6 * N4
                    if C < MIN_C:
                        continue
                    # 早上 72 次：优先放 a 最小的配对
                    left = SUM_M
                    cost = 0
                    for a, cnt in ((0, N0), (1, N1), (2, N2), (3, N3), (4, N4)):
                        take = min(left, cnt)
                        cost += 2 * a * take
                        left -= take
                        if left == 0:
                            break
                    if left > 0:
                        continue
                    excess = 2 * C + cost
                    if best is None or excess < best:
                        best = excess
                        best_cfg = (N0, N1, N2, N3, N4, C)

    print(f"best EE excess = {best}")
    print(f"  achieved at (N0,N1,N2,N3,N4) = {best_cfg[:5]}, Sum C(a,2) = {best_cfg[5]}")
    print(f"  pool-level (relaxation) bound was 84")
    print()
    if best is None:
        print("no feasible configuration")
        return 1
    if best >= 84:
        print(f"=> B1 的边际价值 = {best - 84} 点")
        print("   结构约束完全被池级界吸收，抬不动。")
    else:
        print(f"=> 意外：结构约束给出比 84 更松的界 {best}，这不可能是对的，请检查。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
