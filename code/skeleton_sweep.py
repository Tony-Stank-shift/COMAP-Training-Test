#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skeleton_sweep.py — 骨架扫描

A1 的 CP-SAT 能给出 30 个不同的 (keep, inh) 候选，每个候选对应
  - 一套不同的上午码（29 个码字怎么分给 29 个人）
  - 一套不同的内部董事下午骨架（K9-3e 的哪一种分解）

对每个可分解的候选，跑一次模拟退火优化下午分配，记录 min Sum(M^2)。
目的是看"最优值随骨架怎么分布"——这决定了 790 到底有多可信。

运行： python code/skeleton_sweep.py [每候选迭代数] [每候选重启数]
输出： results/skeleton_sweep.json
"""

import itertools
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageA_align as AL          # noqa: E402
import stageA_local_search as LS   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "results", "skeleton_sweep.json")
N_INH = 9
EXTERNALS = list(range(10, 30))


def triangle_of(block):
    deg = {}
    for a, c in block:
        deg[a] = deg.get(a, 0) + 1
        deg[c] = deg.get(c, 0) + 1
    return sorted(v for v, d in deg.items() if d == 2)


def build_skeleton(code, kk, ii, blocks_pool):
    """返回 (member_to_codeword, ihg) 或 None。"""
    Ms = AL.matchings_from_selection(code, ii)
    used = [tuple(sorted(e)) for m in Ms for e in m]
    if len(set(used)) != 9:
        return None
    all_edges = set(itertools.combinations(range(N_INH), 2))
    remaining = all_edges - set(used)
    if len(remaining) != 27:
        return None
    sol = AL.find_decomposition(remaining, blocks_pool)
    if sol is None:
        return None

    ihg = []
    for b in sol:
        edges = [tuple(e) for e in b]
        tri = triangle_of(edges)
        if len(tri) != 3:
            return None
        g = {x: 0 for x in tri}
        gi = 1
        for e in edges:
            if e[0] in tri and e[1] in tri:
                continue
            g[e[0]] = gi
            g[e[1]] = gi
            gi += 1
        if gi != 4 or sorted(g) != list(range(N_INH)):
            return None
        ihg.append({lab + 1: grp for lab, grp in g.items()})   # label -> member

    m2c = {}
    for lab, ci in enumerate(sorted(ii)):
        m2c[lab + 1] = list(code[ci])
    ext = [code[i] for i in kk if i not in set(ii)]
    if len(ext) != 20:
        return None
    for j, cw in enumerate(ext):
        m2c[10 + j] = list(cw)
    return m2c, ihg


def random_init(rnd):
    grp = [dict() for _ in range(4)]
    for s in range(4):
        lst = list(EXTERNALS)
        rnd.shuffle(lst)
        for idx, e in enumerate(lst):
            grp[s][e] = idx // 5
    return grp


def main():
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 250000
    restarts = int(sys.argv[2]) if len(sys.argv) > 2 else 2

    AL.check_latin(AL.LATIN)
    code = AL.valid_codewords(AL.LATIN)
    print(f"[sweep] valid codewords = {len(code)}; iters={iters} restarts={restarts}",
          flush=True)

    blocks_pool = [b for b in AL.all_k3_3k2(list(range(N_INH))) if AL.shape_ok(b)]
    print(f"[sweep] K9 blocks pool = {len(blocks_pool)}", flush=True)

    cands = AL.solve_alignment(code, max_solutions=30)
    print(f"[sweep] A1 candidates = {len(cands)}", flush=True)

    rows = []
    for idx, (kk, ii) in enumerate(cands):
        sk = build_skeleton(code, kk, ii, blocks_pool)
        if sk is None:
            print(f"  [{idx:>2}] no decomposition, skipped", flush=True)
            continue
        m2c, ihg = sk
        wM = LS.morning_matrix(m2c)
        if sum(wM.values()) != 168:
            print(f"  [{idx:>2}] morning co-memberships != 168, skipped", flush=True)
            continue

        best = None
        for r in range(restarts):
            rnd = random.Random(20261128 + 1000 * idx + r)
            grp = random_init(rnd)
            sq, _ = LS.sa(grp, ihg, wM, iters, seed=20261128 + 1000 * idx + r)
            if best is None or sq < best:
                best = sq
        rows.append(dict(candidate=idx, keep=kk, inh=ii, best_sum_sq=best))
        print(f"  [{idx:>2}] best Sum(M^2) = {best}", flush=True)

    if not rows:
        print("[sweep] FAIL: no usable skeleton")
        return 1

    vals = sorted(r["best_sum_sq"] for r in rows)
    n = len(vals)
    print()
    print(f"[sweep] usable skeletons = {n}")
    print(f"[sweep] min = {vals[0]}   max = {vals[-1]}   median = {vals[n//2]}")
    print(f"[sweep] all values: {vals}")

    payload = dict(iters=iters, restarts=restarts, n_skeletons=n,
                   values=vals, rows=rows)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[sweep] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
