#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageC_general.py — 阶段 C：参数化推广

题目原文："It would be ideal if the algorithm could also be used to make
assignments for future meetings involving different levels of participation
for each type of attendee."

本脚本把前两个阶段的两块核心都泛化到任意参数：

  参数集 P = {
      n       : 总人数
      h       : 内部董事人数（其余 n-h 为外部）
      officers: 上午每组对应一位高管，故上午组数 = 高管数
      S_m     : 上午场次数
      S_a     : 下午场次数
      G_a     : 下午每组数
  }
  每场按「尽量均分」出容量画像；内部董事按 2-A 档（|i_g − r_g| ≤ 1）分配。

两块：
  (1) three_pool_bound(P) : 三池分解下界（解析，瞬时）
  (2) solve(P)            : CP-SAT 直接排组（通用求解器，时限可控）

运行： python code/stageC_general.py
输出： results/stageC_general.json
"""

import itertools
import json
import math
import os
import sys
import time

from ortools.sat.python import cp_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "results", "stageC_general.json")


# ----------------------------------------------------------------------------
# 通用工具
# ----------------------------------------------------------------------------

def balanced(n, k):
    """把 n 尽量均分到 k 组，返回升序列表。"""
    base, rem = divmod(n, k)
    return [base] * (k - rem) + [base + 1] * rem


def minsq(n_pairs, total):
    """给定 n_pairs 个配对、碰面总和 total，最小化 ΣM²（尽量摊平）。"""
    if n_pairs == 0:
        return 0
    q, r = divmod(total, n_pairs)
    return (n_pairs - r) * q * q + r * (q + 1) * (q + 1)


def inhouse_dists(sizes, h):
    """枚举满足 |i_g − r_g| ≤ 1 且 Σ i_g = h 的内部董事分配向量。"""
    n = sum(sizes)
    lo_hi = []
    for sz in sizes:
        r = h * sz / n
        lo, hi = math.floor(r), math.ceil(r)
        cand = sorted({max(0, lo), min(sz, hi), max(0, lo - 1), min(sz, hi + 1)})
        lo_hi.append([c for c in cand if abs(c - r) <= 1 + 1e-9])
    out = []
    for combo in itertools.product(*lo_hi):
        if sum(combo) == h and all(0 <= c <= s for c, s in zip(combo, sizes)):
            out.append(tuple(combo))
    return sorted(set(out))


# ----------------------------------------------------------------------------
# (1) 三池分解下界
# ----------------------------------------------------------------------------

def pool_sums(sizes, dist):
    """单个场次的一池碰面总和 (IH, EE, cross)。"""
    ih = ee = cross = 0
    for sz, i in zip(sizes, dist):
        e = sz - i
        ih += i * (i - 1) // 2
        ee += e * (e - 1) // 2
        cross += i * e
    return ih, ee, cross


def three_pool_bound(P):
    """返回 (下界, 达到该界的配置描述)。"""
    n, h = P["n"], P["h"]
    m_sizes = balanced(n, P["officers"])
    a_sizes = balanced(n, P["G_a"])

    m_dists = inhouse_dists(m_sizes, h)
    a_dists = inhouse_dists(a_sizes, h)
    if not m_dists or not a_dists:
        return None, "no 2-A feasible in-house distribution"

    # 每个场次的配置 -> 该场的 (IH, EE, cross)
    m_opts = [pool_sums(m_sizes, d) for d in m_dists]
    a_opts = [pool_sums(a_sizes, d) for d in a_dists]

    # 跨场次组合：总数是各场之和
    best = None
    best_cfg = None
    m_set = sorted(set(m_opts))
    a_set = sorted(set(a_opts))

    def enum_opts(opts, cnt):
        if len(opts) ** cnt > 300000:
            return [tuple(opts[0]) * cnt]
        return itertools.product(opts, repeat=cnt)

    pool_pairs = (h * (h - 1) // 2, (n - h) * (n - h - 1) // 2, h * (n - h))
    for mcombo in enum_opts(m_set, P["S_m"]):
        msum = tuple(sum(x) for x in zip(*mcombo))
        for acombo in enum_opts(a_set, P["S_a"]):
            asum = tuple(sum(x) for x in zip(*acombo))
            tot = tuple(a + b for a, b in zip(msum, asum))
            val = sum(minsq(pool_pairs[i], tot[i]) for i in range(3))
            if best is None or val < best:
                best = val
                best_cfg = dict(pool_totals=tot, m_sizes=m_sizes, a_sizes=a_sizes)
    return best, best_cfg


# ----------------------------------------------------------------------------
# (2) 通用 CP-SAT 排组
# ----------------------------------------------------------------------------

def solve(P, time_limit=60.0, minimize=True):
    n, h = P["n"], P["h"]
    G_m = P["officers"]
    G_a = P["G_a"]
    S_m, S_a = P["S_m"], P["S_a"]
    m_cap = balanced(n, G_m)
    a_cap = balanced(n, G_a)
    m_dists = inhouse_dists(m_cap, h)
    a_dists = inhouse_dists(a_cap, h)

    model = cp_model.CpModel()
    # 上午：每人每场一个组号；每人的组号向量必须两两不同（判据 1）
    gm = {}
    for s in range(S_m):
        for m in range(n):
            gm[s, m] = model.NewIntVar(0, G_m - 1, f"gm{s}_{m}")
    for m in range(n):
        model.AddAllDifferent([gm[s, m] for s in range(S_m)])
    for s in range(S_m):
        # 容量与内部董事数
        for k in range(G_m):
            b = [model.NewBoolVar(f"mb{s}_{k}_{m}") for m in range(n)]
            for m in range(n):
                model.Add(gm[s, m] == k).OnlyEnforceIf(b[m])
                model.Add(gm[s, m] != k).OnlyEnforceIf(b[m].Not())
            model.Add(sum(b) == m_cap[k])
            inh = sum(b[m] for m in range(h))
            vals = {d[k] for d in m_dists}
            model.AddAllowedAssignments([inh], [[v] for v in sorted(vals)])

    # 下午
    ga = {}
    for s in range(S_a):
        for m in range(n):
            ga[s, m] = model.NewIntVar(0, G_a - 1, f"ga{s}_{m}")
    for s in range(S_a):
        for k in range(G_a):
            b = [model.NewBoolVar(f"ab{s}_{k}_{m}") for m in range(n)]
            for m in range(n):
                model.Add(ga[s, m] == k).OnlyEnforceIf(b[m])
                model.Add(ga[s, m] != k).OnlyEnforceIf(b[m].Not())
            model.Add(sum(b) == a_cap[k])
            inh = sum(b[m] for m in range(h))
            vals = {d[k] for d in a_dists}
            model.AddAllowedAssignments([inh], [[v] for v in sorted(vals)])

    # 目标：min ΣM²（线性化为 Σ(M²−M)）
    weights = []

    def add_excess(var, tag):
        for k in range(2, S_m + S_a + 1):
            nk = model.NewBoolVar(f"n{k}_{tag}")
            model.Add(var == k).OnlyEnforceIf(nk)
            model.Add(var != k).OnlyEnforceIf(nk.Not())
            weights.append((k * k - k) * nk)

    same = {}
    for s in range(S_m):
        for i, j in itertools.combinations(range(n), 2):
            v = model.NewBoolVar(f"sm{s}_{i}_{j}")
            model.Add(gm[s, i] == gm[s, j]).OnlyEnforceIf(v)
            model.Add(gm[s, i] != gm[s, j]).OnlyEnforceIf(v.Not())
            same[("m", s, i, j)] = v
    for s in range(S_a):
        for i, j in itertools.combinations(range(n), 2):
            v = model.NewBoolVar(f"sa{s}_{i}_{j}")
            model.Add(ga[s, i] == ga[s, j]).OnlyEnforceIf(v)
            model.Add(ga[s, i] != ga[s, j]).OnlyEnforceIf(v.Not())
            same[("a", s, i, j)] = v

    Mvars = {}
    for i, j in itertools.combinations(range(n), 2):
        mv = model.NewIntVar(0, S_m + S_a, f"M{i}_{j}")
        model.Add(mv == sum(same[("m", s, i, j)] for s in range(S_m))
                  + sum(same[("a", s, i, j)] for s in range(S_a)))
        Mvars[(i, j)] = mv
        add_excess(mv, f"{i}_{j}")

    if minimize:
        model.Minimize(sum(weights))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_search_workers = 8
    st = solver.Solve(model)
    ok = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    if not ok:
        return None
    sched_m = [[[m for m in range(n) if solver.Value(gm[s, m]) == k] for k in range(G_m)]
               for s in range(S_m)]
    sched_a = [[[m for m in range(n) if solver.Value(ga[s, m]) == k] for k in range(G_a)]
               for s in range(S_a)]
    M = {}
    for i, j in itertools.combinations(range(n), 2):
        M[(i, j)] = solver.Value(Mvars[(i, j)])
    ssq = sum(v * v for v in M.values())
    return dict(status=solver.StatusName(st), morning=sched_m, afternoon=sched_a,
                sum_sq=ssq, max_M=max(M.values()), M=M)


# ----------------------------------------------------------------------------
# 演示
# ----------------------------------------------------------------------------

CASES = [
    dict(name="原题（29 人 / 9 内部 / 6 高管 / 3 上午 / 4 下午）",
         n=29, h=9, officers=6, S_m=3, S_a=4, G_a=4),
    dict(name="扩容（30 人 / 10 内部 / 6 高管 / 3 上午 / 4 下午）",
         n=30, h=10, officers=6, S_m=3, S_a=4, G_a=4),
    dict(name="缩编（24 人 / 8 内部 / 5 高管 / 3 上午 / 3 下午）",
         n=24, h=8, officers=5, S_m=3, S_a=3, G_a=3),
    dict(name="多高管（28 人 / 9 内部 / 7 高管 / 3 上午 / 4 下午）",
         n=28, h=9, officers=7, S_m=3, S_a=4, G_a=4),
]


def refine(state, P, iters=400000, seed=7):
    """通用模拟退火：同场内两人换组，保持容量与判据 1，最小化 ΣM²。

    state[s] = 该场的组列表（上午场在前，下午场在后）。
    返回 (best_sum_sq, best_state)。
    """
    import random

    n = P["n"]
    h = P["h"]
    S_m = P["S_m"]
    m_cap = balanced(n, P["officers"])
    a_cap = balanced(n, P["G_a"])
    m_allowed = inhouse_dists(m_cap, h)
    a_allowed = inhouse_dists(a_cap, h)
    m_allow = [{d[k] for d in m_allowed} for k in range(len(m_cap))]
    a_allow = [{d[k] for d in a_allowed} for k in range(len(a_cap))]

    st = [[sorted(g) for g in groups] for groups in state]
    S = len(st)
    M = {}
    for groups in st:
        for g in groups:
            for a, b in itertools.combinations(sorted(g), 2):
                M[(a, b)] = M.get((a, b), 0) + 1
    cur = sum(v * v for v in M.values())
    best = cur
    best_state = [[list(g) for g in groups] for groups in st]

    def c1_ok(s, m, target):
        if s >= S_m:
            return True
        for ss in range(S_m):
            if ss == s:
                continue
            for gi, g in enumerate(st[ss]):
                if m in g:
                    if gi == target:
                        return False
                    break
        return True

    def ih_ok(s, gi, groups):
        allow = (m_allow if s < S_m else a_allow)[gi]
        return sum(1 for x in groups[gi] if x < h) in allow

    rnd = random.Random(seed)
    for it in range(iters):
        s = rnd.randrange(S)
        groups = st[s]
        if len(groups) < 2:
            continue
        g1, g2 = rnd.sample(range(len(groups)), 2)
        m1 = rnd.choice(groups[g1])
        m2 = rnd.choice(groups[g2])
        if not c1_ok(s, m1, g2) or not c1_ok(s, m2, g1):
            continue

        # 候选结果（先算 in-house 合法性）
        groups[g1].remove(m1); groups[g1].append(m2)
        groups[g2].remove(m2); groups[g2].append(m1)
        ok = ih_ok(s, g1, groups) and ih_ok(s, g2, groups)
        if not ok:
            groups[g1].remove(m2); groups[g1].append(m1)
            groups[g2].remove(m1); groups[g2].append(m2)
            continue

        d = 0
        for x in groups[g1]:
            if x == m2:
                continue
            k = (m2, x) if m2 < x else (x, m2)
            v = M.get(k, 0)
            d += (v + 1) ** 2 - v * v
            k2 = (m1, x) if m1 < x else (x, m1)
            v2 = M.get(k2, 0)
            d += (v2 - 1) ** 2 - v2 * v2
        for x in groups[g2]:
            if x == m1:
                continue
            k = (m1, x) if m1 < x else (x, m1)
            v = M.get(k, 0)
            d += (v + 1) ** 2 - v * v
            k2 = (m2, x) if m2 < x else (x, m2)
            v2 = M.get(k2, 0)
            d += (v2 - 1) ** 2 - v2 * v2

        T = 1.0 * (0.02 / 1.0) ** (it / max(1, iters - 1))
        import math
        if d <= 0 or rnd.random() < math.exp(-d / T):
            for x in groups[g1]:
                if x == m2:
                    continue
                for key, delta in (((m1, x) if m1 < x else (x, m1), -1),
                                   ((m2, x) if m2 < x else (x, m2), +1)):
                    M[key] = M.get(key, 0) + delta
            for x in groups[g2]:
                if x == m1:
                    continue
                for key, delta in (((m1, x) if m1 < x else (x, m1), +1),
                                   ((m2, x) if m2 < x else (x, m2), -1)):
                    M[key] = M.get(key, 0) + delta
            groups[g1].sort()
            groups[g2].sort()
            cur += d
            if cur < best:
                best = cur
                best_state = [[list(g) for g in groups] for groups in st]
        else:
            groups[g1].remove(m2); groups[g1].append(m1)
            groups[g2].remove(m1); groups[g2].append(m2)
            groups[g1].sort()
            groups[g2].sort()
    return best, best_state


def main():
    rows = []
    for P in CASES:
        print("=" * 78)
        print(P["name"])
        lb, cfg = three_pool_bound(P)
        print(f"  三池下界 = {lb}")
        if cfg:
            print(f"  上午容量 {cfg['m_sizes']}   下午容量 {cfg['a_sizes']}")
            print(f"  达到下界的池总和 (IH, EE, cross) = {cfg['pool_totals']}")
        if lb is None:
            rows.append(dict(P=P, lower_bound=None))
            continue

        res = solve(P, time_limit=45.0)
        if res is None:
            print("  CP-SAT: 无解（时限内）")
            rows.append(dict(P=P, lower_bound=lb, status="no solution"))
            continue
        print(f"  CP-SAT 排组: status={res['status']}  ΣM²={res['sum_sq']}  "
              f"max M={res['max_M']}  gap=+{res['sum_sq'] - lb}")
        # 通用 SA 改进
        t0 = time.perf_counter()
        ref_sq, ref_state = refine(res["morning"] + res["afternoon"], P,
                                   iters=300000, seed=11)
        dt_sa = time.perf_counter() - t0
        print(f"  SA 改进    : ΣM² {res['sum_sq']} -> {ref_sq}  "
              f"({dt_sa:.1f}s)  gap=+{ref_sq - lb}")
        # 判据 1 校验（对 SA 之后的解）
        bad = 0
        S_m = P["S_m"]
        for m in range(P["n"]):
            seen = []
            for s in range(S_m):
                for k, g in enumerate(ref_state[s]):
                    if m in g:
                        seen.append(k)
                        break
            if len(set(seen)) != S_m:
                bad += 1
        print(f"  判据 1 违反人数 = {bad}")
        # 容量校验
        cap_bad = 0
        for s, groups in enumerate(ref_state):
            want = balanced(P["n"], P["officers"] if s < S_m else P["G_a"])
            if sorted((len(g) for g in groups)) != want:
                cap_bad += 1
        print(f"  容量违反场次数 = {cap_bad}")
        rows.append(dict(P=P, lower_bound=lb, status=res["status"],
                         sum_sq_cpsat=res["sum_sq"], sum_sq_sa=ref_sq,
                         max_M=res["max_M"],
                         gap=ref_sq - lb, c1_violations=bad,
                         capacity_violations=cap_bad))

    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=2)
    print()
    print(f"[C] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
