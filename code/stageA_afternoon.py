#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_afternoon.py — 阶段 A2：下午层耦合 + 完整排程拼装

输入：results/stageA_align.json（A1 的上午层 + 内部董事骨架）
任务：把 20 名外部董事分配到 4 个下午场，每场 4 组、每组恰好 5 名外部董事，
      其中「三角形组」再加 3 名内部董事凑成 8 人组，其余三组各加 2 名凑成 7 人组。

目标：minimize N2 = #{(i,j) : M_ij = 2}，约束 M_ij <= 2。
      因为 ΣM_ij ≡ 532 是常数，min ΣM² ⟺ min N2（在 M<=2 下）。

理论目标：N2 = 129，N1 = 274，N0 = 3（三对内部董事永不同组），ΣM² = 790。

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


def load():
    with open(IN_PATH, encoding="utf-8") as fh:
        J = json.load(fh)
    m2c = {int(k): v for k, v in J["member_to_codeword"].items()}   # officer 1..6
    label_to_member = {int(k): v for k, v in J["label_to_member"].items()}
    blocks = []   # per afternoon session: [triangle(list of 3 members)] + 3 pairs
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
    return m2c, label_to_member, blocks, J


def morning_matrix(m2c):
    """wM(i,j) = 上午 3 场同组次数。"""
    wM = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        wM[(i, j)] = sum(1 for s in range(3) if m2c[i][s] == m2c[j][s])
    return wM


def afternoon_inhouse_groups(blocks):
    """session -> {in-house member: group index 0..3}；group 0 = 三角形组（8 人）。"""
    out = []
    for blk in blocks:
        g = {}
        for m in blk[0]:
            g[m] = 0
        for gi in range(1, 4):
            for m in blk[gi]:
                g[m] = gi
        assert sorted(g) == list(range(1, N_INHOUSE + 1)), "in-house split invalid"
        out.append(g)
    return out


def solve(wM, ihg, blocks, bound=2, time_limit=240.0):
    model = cp_model.CpModel()

    # 外部董事在每场所在组
    gv = {(s, e): model.NewIntVar(0, GROUPS_PM - 1, f"g{s}_{e}")
          for s in range(SESSIONS_PM) for e in EXTERNALS}
    # 组指示
    cv = {}
    for s in range(SESSIONS_PM):
        for e in EXTERNALS:
            for k in range(GROUPS_PM):
                b = model.NewBoolVar(f"c{s}_{e}_{k}")
                model.Add(gv[s, e] == k).OnlyEnforceIf(b)
                model.Add(gv[s, e] != k).OnlyEnforceIf(b.Not())
                cv[s, e, k] = b
        for k in range(GROUPS_PM):
            model.Add(sum(cv[s, e, k] for e in EXTERNALS) == 5)   # 每组 5 名外部

    # 外部-外部：同组指示
    same = {}
    for s in range(SESSIONS_PM):
        for a, b in itertools.combinations(EXTERNALS, 2):
            sv = model.NewBoolVar(f"same{s}_{a}_{b}")
            model.Add(gv[s, a] == gv[s, b]).OnlyEnforceIf(sv)
            model.Add(gv[s, a] != gv[s, b]).OnlyEnforceIf(sv.Not())
            same[s, a, b] = sv

    # 非内部董事配对：m = wM + Σ_s same
    m_ee = {}
    for a, b in itertools.combinations(EXTERNALS, 2):
        mv = model.NewIntVar(0, 7, f"mee_{a}_{b}")
        model.Add(mv == wM[(a, b)] + sum(same[s, a, b] for s in range(SESSIONS_PM)))
        model.Add(mv <= bound)
        m_ee[(a, b)] = mv

    m_cross_expr = {}
    for i in range(1, N_INHOUSE + 1):
        for e in EXTERNALS:
            expr = wM[(i, e)] + sum(cv[s, e, ihg[s][i]] for s in range(SESSIONS_PM))
            mv = model.NewIntVar(0, 7, f"mcr_{i}_{e}")
            model.Add(mv == expr)
            model.Add(mv <= bound)
            m_cross_expr[(i, e)] = mv

    # 内部-内部：完全由 A1 构造决定，无自由度
    m_ii = {}
    in_block = set()
    for blk in blocks:
        tri = blk[0]                       # 三角形：3 名内部董事同组
        for a, b in itertools.combinations(tri, 2):   # 三角形的 3 条边（v1 漏掉的就是这 3×4=12 条）
            in_block.add(tuple(sorted((a, b))))
        for e in blk[1:]:                  # 另外 3 组各 2 名
            in_block.add(tuple(sorted(e)))
    assert len(in_block) == 4 * 6, f"in-house afternoon edges = {len(in_block)}, expect 24"
    for i, j in itertools.combinations(range(1, N_INHOUSE + 1), 2):
        m_ii[(i, j)] = wM[(i, j)] + (1 if (i, j) in in_block else 0)
        assert m_ii[(i, j)] <= bound, f"in-house pair {(i,j)} exceeds bound: {m_ii[(i,j)]}"

    # N2 计数
    n2_vars = []
    for key, mv in list(m_ee.items()):
        nv = model.NewBoolVar(f"n2_{key[0]}_{key[1]}")
        model.Add(mv == 2).OnlyEnforceIf(nv)
        model.Add(mv != 2).OnlyEnforceIf(nv.Not())
        n2_vars.append(nv)
    for key, expr in m_cross_expr.items():
        nv = model.NewBoolVar(f"n2x_{key[0]}_{key[1]}")
        model.Add(expr == 2).OnlyEnforceIf(nv)
        model.Add(expr != 2).OnlyEnforceIf(nv.Not())
        n2_vars.append(nv)
    for key, val in m_ii.items():
        if val == 2:
            n2_vars.append(model.NewConstant(1))
    model.Minimize(sum(n2_vars))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    solver.parameters.random_seed = 20261128
    st = solver.Solve(model)
    return st, solver, gv, cv, m_ee, m_cross_expr, m_ii, solver.StatusName(st)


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
    m2c, label_to_member, blocks, J = load()
    wM = morning_matrix(m2c)
    ihg = afternoon_inhouse_groups(blocks)

    print(f"[A2] loaded A1: {N_MEMBERS} members, {len(blocks)} afternoon blocks")
    print(f"[A2] morning co-memberships = {sum(wM.values())} (expect 168)")
    assert sum(wM.values()) == 168

    st, solver, gv, cv, m_ee, m_cross, m_ii, status = solve(wM, ihg, blocks, bound=2)
    print(f"[A2] stage 1 (M<=2, min N2): status = {status}")
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("[A2] INFEASIBLE with M<=2 -> bound is NOT attainable; need relaxed run")
        return 2

    sched = build_schedule(solver, cv, ihg)

    # 完整核验
    full = []
    for s, day in enumerate(sched):
        sizes = sorted((len(v) for v in day.values()), reverse=True)
        ihc = sorted((sum(1 for x in v if x <= N_INHOUSE) for v in day.values()), reverse=True)
        assert sizes == [8, 7, 7, 7], f"afternoon session {s+1} sizes {sizes}"
        assert ihc == [3, 2, 2, 2], f"afternoon session {s+1} in-house {ihc}"
        full.append(day)
    print("[A2] afternoon capacity OK: 4 sessions x (8,7,7,7), in-house (3,2,2,2)")

    # 汇总 M
    M = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        if j <= N_INHOUSE:
            val = m_ii[(i, j)]
        elif i > N_INHOUSE:
            val = solver.Value(m_ee[(i, j)])
        else:
            val = solver.Value(m_cross[(i, j)])
        M[(i, j)] = val

    # 独立重算：不经过模型变量，直接从两张排组表数
    M_check = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        v = sum(1 for s in range(3) if m2c[i][s] == m2c[j][s])
        for day in full:
            v += sum(1 for grp in day.values() if i in grp and j in grp)
        M_check[(i, j)] = v
    mism = [(k, M[k], M_check[k]) for k in M if M[k] != M_check[k]]
    assert not mism, f"model vs recount mismatch (first 5): {mism[:5]}"
    print(f"[A2] independent recount matches model on all {len(M)} pairs")

    dist = {k: sum(1 for v in M.values() if v == k) for k in range(0, 8)}
    total = sum(M.values())
    sumsq = sum(v * v for v in M.values())
    print()
    print(f"[A2] ΣM   = {total}   (expect 532)")
    print(f"[A2] maxM = {max(M.values())}   (bound 2)")
    print(f"[A2] ΣM²  = {sumsq}   (theoretical lower bound 790)")
    print(f"[A2] distribution: " + ", ".join(f"{k}次:{dist[k]}" for k in range(8) if dist[k]))
    assert total == 532

    ih_pairs = [v for (i, j), v in M.items() if j <= N_INHOUSE]
    cross = [v for (i, j), v in M.items() if i <= N_INHOUSE < j]
    ee = [v for (i, j), v in M.items() if i > N_INHOUSE]
    print(f"[A2] pool totals: IH={sum(ih_pairs)} (expect 33), "
          f"cross={sum(cross)}, EE={sum(ee)}")
    print(f"[A2] IH 分布: " + ", ".join(f"{k}次:{ih_pairs.count(k)}" for k in sorted(set(ih_pairs))))

    gap = sumsq - 790
    print()
    if gap == 0 and dist[2] == 129 and dist[0] == 3:
        print("[A2] *** OPTIMAL: 790 ATTAINED ***  -> paper can claim 'we attain the bound'")
    else:
        print(f"[A2] bound NOT attained: ΣM² = {sumsq}, gap = +{gap} over 790")

    payload = dict(
        afternoon_schedule=[{str(k): v for k, v in day.items()} for day in sched],
        morning_schedule=J["morning_schedule"],
        member_to_codeword=J["member_to_codeword"],
        M={f"{i},{j}": v for (i, j), v in M.items()},
        metrics=dict(sum_M=total, max_M=max(M.values()), sum_sq=sumsq,
                     distribution={str(k): dist[k] for k in range(8)},
                     lower_bound=790, gap=gap),
    )
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[A2] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
