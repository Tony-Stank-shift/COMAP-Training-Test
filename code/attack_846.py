#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
attack_846.py — 按诊断出的方向定向搜索

诊断结论：理想解的必要条件是
    上午没见过的 cross 配对（93 对），下午必须至少碰一次。
当前最好解 846 违反它（有 4 对 cross 碰 0 次）。

本脚本在 SA 里把这条件做成重罚项（lambda 很大），看能否：
  (a) 先满足条件，再在满足条件的解里最小化 Sum(M^2)
  (b) 若能压到 846 以下，就是新纪录；若压不动，说明这条件代价高昂

运行： python code/attack_846.py [迭代数] [重启数] [lambda]
输出： results/attack_best.json
"""

import itertools
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageA_afternoon as A   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "results", "attack_best.json")

N_INH = 9
EXTERNALS = list(range(10, 30))
SESSIONS = 4
GROUPS = 4


def key(a, b):
    return (a, b) if a < b else (b, a)


def run(iters, restarts, lam):
    m2c, blocks, J = A.load()
    ihg = A.afternoon_inhouse_groups(blocks)
    wM = A.morning_matrix(m2c)

    # 需要覆盖的 (in-house, external) 对（上午没见过的）
    must = [(i, e) for i in range(1, 10) for e in EXTERNALS if wM[(i, e)] == 0]
    must_set = set(must)
    print(f"[attack] cross pairs that must be covered in the afternoon = {len(must_set)}",
          flush=True)

    best_overall = None
    for r in range(restarts):
        rnd = random.Random(4242 + r)
        # 随机初始
        grp = [dict() for _ in range(SESSIONS)]
        for s in range(SESSIONS):
            lst = list(EXTERNALS)
            rnd.shuffle(lst)
            for idx, e in enumerate(lst):
                grp[s][e] = idx // 5

        # 状态：M（全部配对）与 cross 的 a 计数
        def build():
            groups = []
            for s in range(SESSIONS):
                gs = {k: set() for k in range(GROUPS)}
                for m in range(1, N_INH + 1):
                    gs[ihg[s][m]].add(m)
                for e in EXTERNALS:
                    gs[grp[s][e]].add(e)
                groups.append(gs)
            M = dict(wM)
            a = {(i, e): 0 for i in range(1, 10) for e in EXTERNALS}
            for s in range(SESSIONS):
                for k in range(GROUPS):
                    mem = sorted(groups[s][k])
                    for x, y in itertools.combinations(mem, 2):
                        M[key(x, y)] = M.get(key(x, y), 0) + 1
                    for i in mem:
                        if i <= N_INH:
                            for e in mem:
                                if e > N_INH:
                                    a[(i, e)] += 1
            return M, a, groups

        M, a, groups = build()
        cur_sq = sum(v * v for v in M.values())
        cur_unc = sum(1 for p in must if a[p] == 0)
        cur = cur_sq + lam * cur_unc

        best = (cur_sq, cur_unc, [dict(g) for g in grp])
        best_local = cur

        for it in range(iters):
            T = 1.2 * (0.02 / 1.2) ** (it / max(1, iters - 1))
            s = rnd.randrange(SESSIONS)
            k1, k2 = rnd.sample(range(GROUPS), 2)
            e1 = rnd.choice([e for e in EXTERNALS if grp[s][e] == k1])
            e2 = rnd.choice([e for e in EXTERNALS if grp[s][e] == k2])
            A_mem = [x for x in groups[s][k1] if x != e1]
            B_mem = [x for x in groups[s][k2] if x != e2]

            d_sq = 0
            for x in A_mem:
                m = M[key(e1, x)]
                d_sq += (m - 1) ** 2 - m * m
            for x in B_mem:
                m = M[key(e1, x)]
                d_sq += (m + 1) ** 2 - m * m
            for x in A_mem:
                m = M[key(e2, x)]
                d_sq += (m + 1) ** 2 - m * m
            for x in B_mem:
                m = M[key(e2, x)]
                d_sq += (m - 1) ** 2 - m * m

            d_unc = 0
            for x in A_mem:
                if x <= N_INH:
                    for e, d in ((e1, -1), (e2, +1)):
                        if (x, e) in must_set:
                            before = a[(x, e)] == 0
                            after = a[(x, e)] + d == 0
                            d_unc += (1 if after else 0) - (1 if before else 0)
            for x in B_mem:
                if x <= N_INH:
                    for e, d in ((e1, +1), (e2, -1)):
                        if (x, e) in must_set:
                            before = a[(x, e)] == 0
                            after = a[(x, e)] + d == 0
                            d_unc += (1 if after else 0) - (1 if before else 0)

            delta = d_sq + lam * d_unc
            if delta <= 0 or rnd.random() < math.exp(-delta / T):
                for x in A_mem:
                    if x <= N_INH:
                        a[(x, e1)] -= 1
                        a[(x, e2)] += 1
                    M[key(e1, x)] -= 1
                    M[key(e2, x)] += 1
                for x in B_mem:
                    if x <= N_INH:
                        a[(x, e1)] += 1
                        a[(x, e2)] -= 1
                    M[key(e1, x)] += 1
                    M[key(e2, x)] -= 1
                groups[s][k1].discard(e1); groups[s][k1].add(e2)
                groups[s][k2].discard(e2); groups[s][k2].add(e1)
                grp[s][e1], grp[s][e2] = k2, k1
                cur_sq += d_sq
                cur_unc += d_unc
                cur += delta
                if cur < best_local:
                    best_local = cur
                    best = (cur_sq, cur_unc, [dict(g) for g in grp])

        print(f"[attack] restart {r}: Sum(M^2) = {best[0]}, uncovered = {best[1]}", flush=True)
        if best_overall is None or (best[1], best[0]) < (best_overall[1], best_overall[0]):
            best_overall = best

    sq, unc, grp = best_overall
    print()
    print(f"[attack] BEST: Sum(M^2) = {sq}, uncovered must-pairs = {unc}")
    print(f"[attack] reference: current best 846, lower bound 790")

    # 独立重算校验
    groups = []
    for s in range(SESSIONS):
        gs = {k: set() for k in range(GROUPS)}
        for m in range(1, N_INH + 1):
            gs[ihg[s][m]].add(m)
        for e in EXTERNALS:
            gs[grp[s][e]].add(e)
        groups.append(gs)
    M = dict(wM)
    for s in range(SESSIONS):
        for k in range(GROUPS):
            for x, y in itertools.combinations(sorted(groups[s][k]), 2):
                M[key(x, y)] = M.get(key(x, y), 0) + 1
    ssq = sum(v * v for v in M.values())
    tot = sum(M.values())
    dist = {}
    for v in M.values():
        dist[v] = dist.get(v, 0) + 1
    for s in range(SESSIONS):
        sizes = sorted((len(groups[s][k]) for k in range(GROUPS)), reverse=True)
        assert sizes == [8, 7, 7, 7], (s, sizes)
        ihc = sorted((sum(1 for x in groups[s][k] if x <= N_INH) for k in range(GROUPS)),
                     reverse=True)
        assert ihc == [3, 2, 2, 2], (s, ihc)
    assert tot == 532
    print(f"[attack] VERIFIED: SumM={tot} max={max(M.values())} SumM^2={ssq}")
    print(f"[attack] distribution: {dict(sorted(dist.items()))}")

    payload = dict(method=f"SA with hard penalty lambda={lam}",
                   iters=iters, restarts=restarts,
                   afternoon_schedule=[{str(k + 1): sorted(groups[s][k]) for k in range(GROUPS)}
                                       for s in range(SESSIONS)],
                   metrics=dict(sum_M=tot, max_M=max(M.values()), sum_sq=ssq,
                                uncovered=unc, gap=ssq - 790, lower_bound=790),
                   M={f"{i},{j}": v for (i, j), v in M.items()})
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[attack] written to {OUT_PATH}")
    return 0


def main():
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 800000
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    lam = float(sys.argv[3]) if len(sys.argv) > 3 else 200.0
    return run(iters, restarts, lam)


if __name__ == "__main__":
    sys.exit(main())
