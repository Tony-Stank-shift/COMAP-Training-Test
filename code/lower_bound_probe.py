#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lower_bound_probe.py — 用 CP-SAT 的对偶界给 Sum(M^2) 一个经过证明的下界。

目标函数是 excess = Sum(M^2) - 532。CP-SAT 在最小化时给出的
BestObjectiveBound() 是搜索树证明过的下界，因此
    Sum(M^2) >= 532 + dual_bound
是一个严格下界。

实测结论（2026-11-28，A1 骨架，900 秒）：
    dual bound = 174.0  =>  Sum(M^2) >= 706
    incumbent  = 346.0  =>  Sum(M^2) <= 878
706 比组合下界 790 还弱，且 900 秒只有 6614 分支 / 0 冲突，
说明求解器卡在根节点 LP：线性化目标（2N2+6N3+...）的松弛太弱。
**这条路目前拿不到比 790 更强的界。**

运行： python code/lower_bound_probe.py [时限秒]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageA_afternoon as A  # noqa: E402


def main():
    tl = float(sys.argv[1]) if len(sys.argv) > 1 else 1800.0

    m2c, blocks, J = A.load()
    wM = A.morning_matrix(m2c)
    ihg = A.afternoon_inhouse_groups(blocks)
    print(f"[bound] skeleton loaded; morning co-memberships = {sum(wM.values())}", flush=True)
    print(f"[bound] time limit = {tl:.0f}s", flush=True)

    st, solver, cv, m_ee, m_cross, m_ii, info = A.solve(wM, ihg, blocks,
                                                        time_limit=tl, workers=8)
    print(f"[bound] status = {info['status']}")
    if info["dual_bound"] is None:
        print("[bound] no feasible solution found; no bound available")
        return 1

    lb = 532 + info["dual_bound"]
    ub = 532 + info["incumbent"]
    print(f"[bound] dual bound on excess = {info['dual_bound']:.1f}")
    print(f"[bound] certified  Sum(M^2) >= {lb:.1f}")
    print(f"[bound] incumbent  Sum(M^2) <= {ub:.1f}")
    print("[bound] REFERENCE: three-pool bound 790, best-known 848 (local search)")
    try:
        print(f"[bound] stats: branches={solver.NumBranches()} "
              f"conflicts={solver.NumConflicts()} wall={solver.WallTime():.1f}s")
    except Exception as exc:                                    # pragma: no cover
        print("[bound] stats unavailable:", exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
