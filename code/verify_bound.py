#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_bound.py — 复现 01-题意还原.md §4.5 的下界 SigmaM^2 >= 790

作用：穷举「判据 2（档位 2-A）」允许的全部场次形态，验证
  1) 每场组内配对可按 IH / EE / X 三池精确计数；
  2) 上午只有 (3,24,29) 与 (3,25,28) 两种形态，下午只有 (6,40,45) 与 (6,41,44)；
  3) 三池最小平方和之和恒为 790，与 t = alpha + beta 无关。

注：打印内容刻意保持纯 ASCII，避免 Windows GBK 控制台下 UnicodeEncodeError。
    中文只出现在注释与异常信息里（异常信息同样可能被打印，故也用 ASCII）。

运行： python code/verify_bound.py
依赖： 仅标准库
"""

import itertools
from math import comb

MORNING_SIZES = [5, 5, 5, 5, 5, 4]
AFTERNOON_SIZES = [8, 7, 7, 7]
# 2-A 档下每组内部董事数的多重集（总和必须等于 9）
MORNING_IH = [2, 2, 2, 1, 1, 1]
AFTERNOON_IH = [3, 2, 2, 2]

N_MEMBERS = 29
N_INHOUSE = 9
N_EXTERNAL = N_MEMBERS - N_INHOUSE
N_MORNING = 3
N_AFTERNOON = 4

TOTAL_PAIRS = N_MORNING * (5 * comb(5, 2) + comb(4, 2)) + N_AFTERNOON * (comb(8, 2) + 3 * comb(7, 2))


def pool_counts(sizes, ih):
    """一场会议按三池拆分的组内配对数 (IH, EE, X)。"""
    ih_pairs = sum(comb(i, 2) for i in ih)
    ee_pairs = sum(comb(n - i, 2) for n, i in zip(sizes, ih))
    cross = sum(i * (n - i) for n, i in zip(sizes, ih))
    return ih_pairs, ee_pairs, cross


def variants(sizes, ih_multiset):
    """ih_multiset 的所有不同排布下得到的 (IH, EE, X) 集合。"""
    return sorted({pool_counts(sizes, list(p)) for p in set(itertools.permutations(ih_multiset))})


def minsq(n, S):
    """n 个非负整数，和固定为 S，最小化平方和（尽量摊平）。"""
    q, r = divmod(S, n)
    return (n - r) * q * q + r * (q + 1) * (q + 1)


def main():
    m = variants(MORNING_SIZES, MORNING_IH)
    a = variants(AFTERNOON_SIZES, AFTERNOON_IH)

    print("morning variants (IH, EE, X):", m)
    print("afternoon variants (IH, EE, X):", a)
    assert {sum(v) for v in m} == {5 * comb(5, 2) + comb(4, 2)}, "morning per-session pair total must be 56"
    assert {sum(v) for v in a} == {comb(8, 2) + 3 * comb(7, 2)}, "afternoon per-session pair total must be 91"
    assert len(m) == 2 and len(a) == 2, "expected exactly 2 variants per time slot"
    print("per-session pair totals OK: morning 56 / afternoon 91\n")

    ih_total = N_MORNING * m[0][0] + N_AFTERNOON * a[0][0]
    assert all(v[0] == m[0][0] for v in m) and all(v[0] == a[0][0] for v in a)
    print(f"IH pool total (shape-independent) = {N_MORNING}*{m[0][0]} + {N_AFTERNOON}*{a[0][0]} = {ih_total}")
    print(f"  counterpart: C({N_INHOUSE},2) = {comb(N_INHOUSE,2)} pairs\n")

    n_ih = comb(N_INHOUSE, 2)
    n_ee = comb(N_EXTERNAL, 2)
    n_x = N_INHOUSE * N_EXTERNAL

    results = []
    # alpha: 上午走「4 人组放 2 名内部董事」的场数
    # beta : 下午走「8 人组放 2 名内部董事」的场数
    for alpha in range(N_MORNING + 1):
        for beta in range(N_AFTERNOON + 1):
            ee = (N_MORNING - alpha) * m[0][1] + alpha * m[1][1] \
                + (N_AFTERNOON - beta) * a[0][1] + beta * a[1][1]
            x = (N_MORNING - alpha) * m[0][2] + alpha * m[1][2] \
                + (N_AFTERNOON - beta) * a[0][2] + beta * a[1][2]
            assert ih_total + ee + x == TOTAL_PAIRS, "three pools must sum to total pair slots"
            bound = minsq(n_ih, ih_total) + minsq(n_x, x) + minsq(n_ee, ee)
            results.append((bound, alpha, beta, ee, x))

    print(f"{'alpha':>5} {'beta':>5} {'EE':>5} {'X':>5} {'SigmaM^2 bound':>16}")
    for bound, al, be, ee, x in results:
        print(f"{al:>5} {be:>5} {ee:>5} {x:>5} {bound:>16}")

    bounds = {r[0] for r in results}
    print()
    print("distinct lower bounds over all combinations:", bounds)
    assert bounds == {790}, f"lower bound must be constant 790, got {bounds}"
    print("PASS: SigmaM^2 >= 790, independent of alpha and beta (t cancels out).")

    # 最优形态核对：129 对碰 2 次 / 274 对碰 1 次 / 3 对碰 0 次
    for bound, al, be, ee, x in results:
        n2 = (x - n_x) + (ee - n_ee)          # 各池「和 - 对数」= 需要抬到 2 的对数
        n1 = (n_ih - 3) + (n_x - (x - n_x)) + (n_ee - (ee - n_ee))
        n0 = 3
        assert n2 + n1 + n0 == comb(N_MEMBERS, 2), "pair distribution must cover all pairs"
        assert n1 + 2 * n2 == TOTAL_PAIRS, "sum of multiplicities must equal 532"
        assert n1 + 4 * n2 == bound, "sum of squares must match the bound"
        assert (n2, n1) == (129, 274), f"optimal shape mismatch: {(n2, n1)}"
    print("PASS: optimal shape = 129 pairs twice / 274 pairs once / 3 pairs never.")


if __name__ == "__main__":
    main()
