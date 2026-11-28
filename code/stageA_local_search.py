#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_local_search.py — 阶段 A2 的局部搜索求解器

为什么不用 CP-SAT 收尾：min Sum(M^2) 线性化成 2N2+6N3+12N4+20N5 后，LP 松弛很弱，
600 秒只到 FEASIBLE 876。这个问题邻域结构很干净（同一场里两个外部董事互换组），
增量评估 O(1)，所以用模拟退火 + 多起点。

目标：min Sum_{i<j} M_ij^2，M = 上午同组次数 + 下午同组次数。
约束（自动满足）：
  - 每场 4 组、每组恰好 5 名外部董事（互换不改变容量）
  - 内部董事位置固定（只换外部董事）
  - 上午层完全不动

运行： python code/stageA_local_search.py [--iters N] [--restarts K]
输出： results/stageA_local_best.json
"""

import argparse
import itertools
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(ROOT, "results", "stageA_align.json")
CUR_PATH = os.path.join(ROOT, "results", "stageA_schedule.json")
OUT_PATH = os.path.join(ROOT, "results", "stageA_local_best.json")

N_MEMBERS = 29
N_INHOUSE = 9
EXTERNALS = list(range(10, 30))
SESSIONS = 4
GROUPS = 4


def load_skeleton():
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
        pairs = [e for e in edges if not (e[0] in tri and e[1] in tri)]
        blocks.append([tri] + [list(e) for e in sorted(pairs)])
    return m2c, blocks


def morning_matrix(m2c):
    wM = {}
    for i, j in itertools.combinations(range(1, N_MEMBERS + 1), 2):
        wM[(i, j)] = sum(1 for s in range(3) if m2c[i][s] == m2c[j][s])
    return wM


def inhouse_groups(blocks):
    out = []
    for blk in blocks:
        g = {}
        for m in blk[0]:
            g[m] = 0
        for gi in range(1, 4):
            for m in blk[gi]:
                g[m] = gi
        out.append(g)
    return out


def key(a, b):
    return (a, b) if a < b else (b, a)


def build_state(grp, ihg, wM):
    """grp[s][e] = group index; 返回 M 字典与 groups[s][k] 成员集合。"""
    groups = []
    for s in range(SESSIONS):
        gsets = {k: set() for k in range(GROUPS)}
        for m in range(1, N_INHOUSE + 1):
            gsets[ihg[s][m]].add(m)
        for e in EXTERNALS:
            gsets[grp[s][e]].add(e)
        groups.append(gsets)
    M = dict(wM)
    for s in range(SESSIONS):
        for k in range(GROUPS):
            for a, b in itertools.combinations(sorted(groups[s][k]), 2):
                M[key(a, b)] = M.get(key(a, b), 0) + 1
    return M, groups


def total_sq(M):
    return sum(v * v for v in M.values())


def sa(grp, ihg, wM, iters, seed, T0=1.2, T1=0.02):
    rnd = random.Random(seed)
    M, groups = build_state(grp, ihg, wM)
    cur = total_sq(M)

    ext_of = {s: {k: sorted(x for x in groups[s][k] if x > N_INHOUSE) for k in range(GROUPS)}
              for s in range(SESSIONS)}

    best = cur
    best_grp = [dict(grp[s]) for s in range(SESSIONS)]

    for it in range(iters):
        T = T0 * (T1 / T0) ** (it / max(1, iters - 1))
        s = rnd.randrange(SESSIONS)
        k1, k2 = rnd.sample(range(GROUPS), 2)
        e1 = rnd.choice(ext_of[s][k1])
        e2 = rnd.choice(ext_of[s][k2])

        A = [x for x in groups[s][k1] if x != e1]
        B = [x for x in groups[s][k2] if x != e2]

        delta = 0
        # e1 out of A, into B ; e2 out of B, into A
        for x in A:
            m = M[key(e1, x)]
            delta += (m - 1) ** 2 - m * m
        for x in B:
            m = M[key(e1, x)]
            delta += (m + 1) ** 2 - m * m
        for x in A:
            m = M[key(e2, x)]
            delta += (m + 1) ** 2 - m * m
        for x in B:
            m = M[key(e2, x)]
            delta += (m - 1) ** 2 - m * m

        if delta <= 0 or rnd.random() < math.exp(-delta / T):
            # 接受：更新状态
            for x in A:
                kk = key(e1, x); M[kk] -= 1
                kk = key(e2, x); M[kk] += 1
            for x in B:
                kk = key(e1, x); M[kk] += 1
                kk = key(e2, x); M[kk] -= 1
            groups[s][k1].discard(e1); groups[s][k1].add(e2)
            groups[s][k2].discard(e2); groups[s][k2].add(e1)
            ext_of[s][k1] = sorted(x for x in groups[s][k1] if x > N_INHOUSE)
            ext_of[s][k2] = sorted(x for x in groups[s][k2] if x > N_INHOUSE)
            cur += delta
            if cur < best:
                best = cur
                best_grp = [dict(grp[s]) for s in range(SESSIONS)]
                # 注意：grp 必须跟着走，见下
                for ss in range(SESSIONS):
                    for e in EXTERNALS:
                        for k in range(GROUPS):
                            if e in groups[ss][k]:
                                best_grp[ss][e] = k
                                break
            grp[s][e1], grp[s][e2] = k2, k1
    return best, best_grp


def verify(grp, ihg, wM, tag):
    M, groups = build_state(grp, ihg, wM)
    ssq = total_sq(M)
    tot = sum(M.values())
    mx = max(M.values())
    dist = {}
    for v in M.values():
        dist[v] = dist.get(v, 0) + 1
    for s in range(SESSIONS):
        sizes = sorted((len(groups[s][k]) for k in range(GROUPS)), reverse=True)
        assert sizes == [8, 7, 7, 7], (tag, s, sizes)
        ihc = sorted((sum(1 for x in groups[s][k] if x <= N_INHOUSE) for k in range(GROUPS)),
                     reverse=True)
        assert ihc == [3, 2, 2, 2], (tag, s, ihc)
    assert tot == 532, (tag, tot)
    print(f"  {tag}: SumM={tot} max={mx} SumM^2={ssq} dist={ {k: dist[k] for k in sorted(dist)} }")
    return ssq, M, groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=400000)
    ap.add_argument("--restarts", type=int, default=6)
    ap.add_argument("--seed-json", default=CUR_PATH)
    args = ap.parse_args()

    m2c, blocks = load_skeleton()
    wM = morning_matrix(m2c)
    ihg = inhouse_groups(blocks)
    print(f"[LS] skeleton loaded; morning co-memberships = {sum(wM.values())}")

    # 初始解：读当前 stageA_schedule.json
    with open(args.seed_json, encoding="utf-8") as fh:
        S = json.load(fh)
    grp0 = [dict() for _ in range(SESSIONS)]
    for s, day in enumerate(S["afternoon_schedule"]):
        for k, members in day.items():
            k = int(k) - 1
            for m in members:
                if m > N_INHOUSE:
                    grp0[s][m] = k
    for s in range(SESSIONS):
        assert sorted(grp0[s]) == EXTERNALS

    print("[LS] baseline (from stageA_schedule.json):")
    base_sq, _, _ = verify(grp0, ihg, wM, "baseline")

    best_sq, best_grp = base_sq, [dict(g) for g in grp0]
    for r in range(args.restarts):
        seed = 20261128 + r
        cur = [dict(g) for g in best_grp] if r > 0 else [dict(g) for g in grp0]
        if r > 0:                       # 扰动
            rnd = random.Random(seed)
            for s in range(SESSIONS):
                ks = list(range(GROUPS))
                for _ in range(6):
                    k1, k2 = rnd.sample(ks, 2)
                    e1 = rnd.choice([e for e in EXTERNALS if cur[s][e] == k1])
                    e2 = rnd.choice([e for e in EXTERNALS if cur[s][e] == k2])
                    cur[s][e1], cur[s][e2] = k2, k1
        sq, gr = sa(cur, ihg, wM, args.iters, seed)
        print(f"[LS] restart {r}: SumM^2 = {sq}  (seed {seed})")
        if sq < best_sq:
            best_sq, best_grp = sq, gr
    print()
    print("[LS] BEST:")
    ssq, M, groups = verify(best_grp, ihg, wM, "best")
    print(f"[LS] gap over bound 790: +{ssq - 790}")

    payload = dict(
        objective="min Sum(M^2)",
        method="simulated annealing, swap two externals within one session",
        afternoon_schedule=[{str(k + 1): sorted(groups[s][k]) for k in range(GROUPS)}
                            for s in range(SESSIONS)],
        M={f"{i},{j}": v for (i, j), v in M.items()},
        metrics=dict(sum_M=sum(M.values()), max_M=max(M.values()), sum_sq=ssq,
                     gap=ssq - 790, lower_bound=790),
    )
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[LS] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
