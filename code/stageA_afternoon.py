#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_afternoon.py — 阶段 A2（v2）：下午层耦合 + 完整排程

v1 的错误（第三方检测 blocker）：
  v1 把 "max M <= 2" 当成 WLOG 的额外约束，最小化 N2 = #{M=2}。
  但该约束不是题面约束，且会让解变差：去掉后一次交换 866 -> 864，SA 到 852。
  根因是 01-题意还原.md §4.3 的论证：用 "碰 3 次则 ΣM² >= 786 > 784" 说明 max<=2 不失一般性，
  但 2-A 条件下的真下界是 790，786 根本不在可行域内，比较无效。
  "min max M 与 min ΣM² 同解" 是错的。

v2 的正确目标：
  ΣM_ij ≡ 532 是常数，故
      ΣM² = ΣM + Σ_{k>=2} (k²-k)·N_k
  最小化 ΣM²  <=>  最小化  2·N2 + 6·N3 + 12·N4 + 20·N5
  这是一个线性目标（N_k 为配对指示变量），不需要"max <= 2"这种人为约束。

运行： python code/stageA_afternoon.py
输出： results/stageA_schedule.json
"""

import itertools
import json
import os
import sys

from ortools.sat.python import cp_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(ROOT, "results", "stageA_align.json")
OUT_PATH = os.path.join(ROOT, "results", "stageA_schedule.json")

N_MEMBERS = 29
N_INHOUSE = 9
EXTERNALS = list(range(10, 30))
SESSIONS_PM = 4
GROUPS_PM = 4
MAX_CO = 5               # wA <= 4, wM <= 1  => m <= 5


def load():
    with open(IN_PATH, encoding="utf-8") as fh:
        J = json.load(fh)
    m2c = {int(k): v for k, v in J["member_to_codeword"].items()}
    blocks = []
    for b in J["afternoon_blocks_member"]:
        edges = [tuple(sorted(int(x) for x in e)) for e in b]
        deg = {}
        for a, c in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[c] = deg.get(c, 0) + 1
        tri = sorted(v for v, d in deg.items() if d == 2)
        assert len(tri) == 3, f"triangle not found in block {edges}"
        pairs = [e for e in edges if not (e[0] in tri and e[1] in tri)]
        assert len(pairs) == 3
        blocks.append([tri] + [list(e) for e in sorted(pairs)])
    return m2c, blocks, J


def morning_matrix(m2c):
    wM = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        wM[(i, j)] = sum(1 for s in range(3) if m2c[i][s] == m2c[j][s])
    return wM


def afternoon_inhouse_groups(blocks):
    out = []
    for blk in blocks:
        g = {}
        for m in blk[0]:
            g[m] = 0
        for gi in range(1, 4):
            for m in blk[gi]:
                g[m] = gi
        assert sorted(g) == list(range(1, N_INHOUSE + 1))
        out.append(g)
    return out


def add_excess(model, mvar, tag, weights):
    """把 (m² - m) 的线性化项加入 weights 列表。"""
    for k in range(2, MAX_CO + 1):
        nk = model.NewBoolVar(f"n{k}_{tag}")
        model.Add(mvar == k).OnlyEnforceIf(nk)
        model.Add(mvar != k).OnlyEnforceIf(nk.Not())
        weights.append((k * k - k) * nk)


def solve(wM, ihg, blocks, time_limit=600.0, workers=8, seed=20261128):
    model = cp_model.CpModel()

    gv = {(s, e): model.NewIntVar(0, GROUPS_PM - 1, f"g{s}_{e}")
          for s in range(SESSIONS_PM) for e in EXTERNALS}
    cv = {}
    for s in range(SESSIONS_PM):
        for e in EXTERNALS:
            for k in range(GROUPS_PM):
                b = model.NewBoolVar(f"c{s}_{e}_{k}")
                model.Add(gv[s, e] == k).OnlyEnforceIf(b)
                model.Add(gv[s, e] != k).OnlyEnforceIf(b.Not())
                cv[s, e, k] = b
        for k in range(GROUPS_PM):
            model.Add(sum(cv[s, e, k] for e in EXTERNALS) == 5)

    same = {}
    for s in range(SESSIONS_PM):
        for a, b in itertools.combinations(EXTERNALS, 2):
            sv = model.NewBoolVar(f"same{s}_{a}_{b}")
            model.Add(gv[s, a] == gv[s, b]).OnlyEnforceIf(sv)
            model.Add(gv[s, a] != gv[s, b]).OnlyEnforceIf(sv.Not())
            same[s, a, b] = sv

    weights = []

    m_ee = {}
    for a, b in itertools.combinations(EXTERNALS, 2):
        mv = model.NewIntVar(0, MAX_CO, f"mee_{a}_{b}")
        model.Add(mv == wM[(a, b)] + sum(same[s, a, b] for s in range(SESSIONS_PM)))
        m_ee[(a, b)] = mv
        add_excess(model, mv, f"ee_{a}_{b}", weights)

    m_cross = {}
    for i in range(1, N_INHOUSE + 1):
        for e in EXTERNALS:
            mv = model.NewIntVar(0, MAX_CO, f"mcr_{i}_{e}")
            model.Add(mv == wM[(i, e)] + sum(cv[s, e, ihg[s][i]] for s in range(SESSIONS_PM)))
            m_cross[(i, e)] = mv
            add_excess(model, mv, f"cr_{i}_{e}", weights)

    m_ii = {}
    in_block = set()
    for blk in blocks:
        for a, b in itertools.combinations(blk[0], 2):
            in_block.add(tuple(sorted((a, b))))
        for e in blk[1:]:
            in_block.add(tuple(sorted(e)))
    assert len(in_block) == 4 * 6, f"in-house afternoon edges = {len(in_block)}, expect 24"
    for i, j in itertools.combinations(range(1, N_INHOUSE + 1), 2):
        v = wM[(i, j)] + (1 if (i, j) in in_block else 0)
        assert v <= 1, f"in-house pair {(i, j)} has M = {v} (must be <= 1)"
        m_ii[(i, j)] = v

    model.Minimize(sum(weights))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = seed
    st = solver.Solve(model)
    solved = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    info = dict(
        status=solver.StatusName(st),
        incumbent=solver.ObjectiveValue() if solved else None,
        dual_bound=solver.BestObjectiveBound() if solved else None,
    )
    return st, solver, cv, m_ee, m_cross, m_ii, info


def build_schedule(solver, cv, ihg):
    sched = []
    for s in range(SESSIONS_PM):
        groups = {k: [] for k in range(GROUPS_PM)}
        for m in range(1, N_INHOUSE + 1):
            groups[ihg[s][m]].append(m)
        for e in EXTERNALS:
            for k in range(GROUPS_PM):
                if solver.Value(cv[s, e, k]) == 1:
                    groups[k].append(e)
                    break
        sched.append({k + 1: sorted(v) for k, v in sorted(groups.items())})
    return sched


def main():
    if not os.path.exists(IN_PATH):
        print(f"[A2] FAIL: {IN_PATH} missing (run stageA_align.py first)")
        return 1
    m2c, blocks, J = load()
    wM = morning_matrix(m2c)
    ihg = afternoon_inhouse_groups(blocks)
    print(f"[A2] loaded A1: {N_MEMBERS} members, {len(blocks)} afternoon blocks")
    print(f"[A2] morning co-memberships = {sum(wM.values())} (expect 168)")
    assert sum(wM.values()) == 168

    st, solver, cv, m_ee, m_cross, m_ii, info = solve(wM, ihg, blocks)
    status = info["status"]
    print(f"[A2] objective = min Sum(M^2) (no artificial max<=2). status = {status}")
    if info["dual_bound"] is not None:
        print(f"[A2] CP-SAT dual bound on excess = {info['dual_bound']:.1f}"
              f"  =>  Sum(M^2) >= {532 + info['dual_bound']:.1f}")
        print(f"[A2] CP-SAT incumbent excess    = {info['incumbent']:.1f}"
              f"  =>  Sum(M^2) <= {532 + info['incumbent']:.1f}")
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("[A2] FAIL: no solution")
        return 2

    sched = build_schedule(solver, cv, ihg)
    full = []
    for s, day in enumerate(sched):
        sizes = sorted((len(v) for v in day.values()), reverse=True)
        ihc = sorted((sum(1 for x in v if x <= N_INHOUSE) for v in day.values()), reverse=True)
        assert sizes == [8, 7, 7, 7], f"afternoon session {s+1} sizes {sizes}"
        assert ihc == [3, 2, 2, 2], f"afternoon session {s+1} in-house {ihc}"
        full.append(day)
    print("[A2] afternoon capacity OK: 4 sessions x (8,7,7,7), in-house (3,2,2,2)")

    M = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        if j <= N_INHOUSE:
            val = m_ii[(i, j)]
        elif i > N_INHOUSE:
            val = solver.Value(m_ee[(i, j)])
        else:
            val = solver.Value(m_cross[(i, j)])
        M[(i, j)] = val

    M_check = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        v = sum(1 for s in range(3) if m2c[i][s] == m2c[j][s])
        for day in full:
            v += sum(1 for grp in day.values() if i in grp and j in grp)
        M_check[(i, j)] = v
    mism = [(k, M[k], M_check[k]) for k in M if M[k] != M_check[k]]
    assert not mism, f"model vs recount mismatch (first 5): {mism[:5]}"
    print(f"[A2] independent recount matches model on all {len(M)} pairs")

    total = sum(M.values())
    sumsq = sum(v * v for v in M.values())
    excess = sumsq - total
    dist = {k: sum(1 for v in M.values() if v == k) for k in range(0, MAX_CO + 1)}
    print()
    print(f"[A2] SumM   = {total}   (expect 532)")
    print(f"[A2] maxM   = {max(M.values())}")
    print(f"[A2] SumM^2 = {sumsq}   (2-A lower bound 790)")
    print(f"[A2] excess = SumM^2 - SumM = {excess}  (objective value)")
    print(f"[A2] distribution: " + ", ".join(f"{k}:{dist[k]}" for k in range(MAX_CO + 1) if dist[k]))
    assert total == 532

    pools = {"IH": [], "cross": [], "EE": []}
    for (i, j), v in M.items():
        if j <= N_INHOUSE:
            pools["IH"].append(v)
        elif i > N_INHOUSE:
            pools["EE"].append(v)
        else:
            pools["cross"].append(v)
    for name, vals in pools.items():
        d = {k: vals.count(k) for k in range(MAX_CO + 1) if vals.count(k)}
        print(f"[A2] {name:<5} pairs={len(vals):>3} sum={sum(vals):>4} dist={d}")

    gap = sumsq - 790
    print()
    print(f"[A2] gap over bound 790: +{gap}")
    if gap == 0:
        print("[A2] *** 790 ATTAINED ***")

    payload = dict(
        objective="min Sum(M^2)  <=>  min 2*N2+6*N3+12*N4+20*N5",
        solver_status=status,
        afternoon_schedule=[{str(k): v for k, v in day.items()} for day in sched],
        morning_schedule=J["morning_schedule"],
        member_to_codeword=J["member_to_codeword"],
        M={f"{i},{j}": v for (i, j), v in M.items()},
        metrics=dict(sum_M=total, max_M=max(M.values()), sum_sq=sumsq,
                     distribution={str(k): dist[k] for k in range(MAX_CO + 1)},
                     lower_bound=790, gap=gap),
    )
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[A2] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
