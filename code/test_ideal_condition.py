#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_ideal_condition.py — 检验"理想解"的（正确的）必要条件是否可行

推导：
  cross 池 Σa = 180 在 180 对上 ⇒ N₀^A = N₂^A（下午层面）。
  M = a + m。理想解要求所有 cross 配对 M ∈ {1,2}。
    - a = 0 的配对必须有 m = 1（否则 M = 0）
    - a = 2 的配对必须有 m = 0（否则 M = 3）
    - a = 1 的配对随便
  而每位内部董事 i 的 z_i = #(a_ie = 0) ≤ r_i = 上午 cross 次数。
  Σ_i z_i = N₀^A 且 Σ_i r_i = 87。

  ⇒ **必要条件：上午没见过的 cross 配对（93 对），下午必须至少碰一次。**

  注意：早前一版脚本把这个条件写成了「上午见过的必须全部避开」（即 z_i = r_i），
  那是过强的条件，INFEASIBLE 不能推出理想解不可达。已修正。

运行： python code/test_ideal_condition.py [时限秒]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageA_afternoon as A  # noqa: E402

from ortools.sat.python import cp_model  # noqa: E402
try:                                      # 保证在 GBK 控制台下也不崩
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main():
    tl = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0

    m2c, blocks, J = A.load()
    ihg = A.afternoon_inhouse_groups(blocks)
    wM = A.morning_matrix(m2c)

    model = cp_model.CpModel()
    gv = {(s, e): model.NewIntVar(0, 3, f"g{s}_{e}")
          for s in range(4) for e in A.EXTERNALS}
    cv = {}
    for s in range(4):
        for e in A.EXTERNALS:
            for k in range(4):
                b = model.NewBoolVar(f"c{s}_{e}_{k}")
                model.Add(gv[s, e] == k).OnlyEnforceIf(b)
                model.Add(gv[s, e] != k).OnlyEnforceIf(b.Not())
                cv[s, e, k] = b
        for k in range(4):
            model.Add(sum(cv[s, e, k] for e in A.EXTERNALS) == 5)

    # 正确必要条件：上午没见过的 cross 配对，下午至少碰一次
    need = 0
    for i in range(1, 10):
        for e in A.EXTERNALS:
            if wM[(i, e)] == 0:
                need += 1
                model.AddBoolOr([cv[s, e, ihg[s][i]] for s in range(4)])
    print(f"[ideal] cross pairs never met in the morning (must meet in afternoon) = {need}")

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = tl
    solver.parameters.num_search_workers = 8
    st = solver.Solve(model)
    print(f"[ideal] status = {solver.StatusName(st)}")

    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("[ideal] INFEASIBLE -> 理想解在该骨架上被这条必要条件排除")
        return 1

    print("[ideal] FEASIBLE -> 这条必要条件不排除理想解")
    print("[ideal] one afternoon assignment satisfying it:")
    for s in range(4):
        groups = {k: [] for k in range(4)}
        for i in range(1, 10):
            groups[ihg[s][i]].append(i)
        for e in A.EXTERNALS:
            groups[solver.Value(gv[s, e])].append(e)
        for k in range(4):
            inh = sorted(x for x in groups[k] if x <= 9)
            ext = sorted(x for x in groups[k] if x > 9)
            print(f"   S{s+1} G{k+1}: in={inh} ext={ext}")

    # 顺带统计这个可行解的质量
    M = sum_m = None
    Mdict = {}
    groups_all = []
    for s in range(4):
        groups = {k: [] for k in range(4)}
        for i in range(1, 10):
            groups[ihg[s][i]].append(i)
        for e in A.EXTERNALS:
            groups[solver.Value(gv[s, e])].append(e)
        groups_all.append(groups)
    import itertools as it
    for i, j in it.combinations(range(1, 30), 2):
        v = wM[(i, j)]
        for groups in groups_all:
            v += sum(1 for g in groups.values() if i in g and j in g)
        Mdict[(i, j)] = v
    ssq = sum(v * v for v in Mdict.values())
    print(f"[ideal] this feasible point has SumM = {sum(Mdict.values())}, "
          f"Sum(M^2) = {ssq}  (reference: best known 846, bound 790)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
