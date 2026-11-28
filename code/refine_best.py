#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
refine_best.py — 对指定的 A1 候选骨架做深度模拟退火

用法： python code/refine_best.py <候选索引> [迭代数] [重启数]

流程：重建该候选的骨架 -> 多起点 SA -> 独立重算校验 -> 落盘
输出： results/refined_best.json
"""

import itertools
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageA_align as AL          # noqa: E402
import stageA_local_search as LS   # noqa: E402
import skeleton_sweep as SW        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "results", "refined_best.json")


def main():
    if len(sys.argv) < 2:
        print("usage: refine_best.py <candidate_idx> [iters] [restarts]")
        return 1
    idx = int(sys.argv[1])
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 2000000
    restarts = int(sys.argv[3]) if len(sys.argv) > 3 else 6

    AL.check_latin(AL.LATIN)
    code = AL.valid_codewords(AL.LATIN)
    blocks_pool = [b for b in AL.all_k3_3k2(list(range(9))) if AL.shape_ok(b)]
    cands = AL.solve_alignment(code, max_solutions=30)
    if idx >= len(cands):
        print(f"[refine] candidate {idx} out of range ({len(cands)})")
        return 1
    kk, ii = cands[idx]
    sk = SW.build_skeleton(code, kk, ii, blocks_pool)
    if sk is None:
        print(f"[refine] candidate {idx} has no decomposition")
        return 1
    m2c, ihg = sk
    wM = LS.morning_matrix(m2c)
    print(f"[refine] candidate {idx}: morning co-memberships = {sum(wM.values())}")
    print(f"[refine] iters={iters} restarts={restarts}", flush=True)

    best = None
    best_grp = None
    for r in range(restarts):
        rnd = random.Random(9137 + 100 * idx + r)
        grp = SW.random_init(rnd)
        sq, gr = LS.sa(grp, ihg, wM, iters, seed=9137 + 100 * idx + r)
        print(f"[refine] restart {r}: Sum(M^2) = {sq}", flush=True)
        if best is None or sq < best:
            best, best_grp = sq, [dict(g) for g in gr]

    # 独立校验：完全不经过 SA 的增量结构，从排组表重数
    M, groups = LS.build_state(best_grp, ihg, wM)
    ssq = LS.total_sq(M)
    tot = sum(M.values())
    dist = {}
    for v in M.values():
        dist[v] = dist.get(v, 0) + 1
    for s in range(4):
        sizes = sorted((len(groups[s][k]) for k in range(4)), reverse=True)
        assert sizes == [8, 7, 7, 7], (s, sizes)
        ihc = sorted((sum(1 for x in groups[s][k] if x <= 9) for k in range(4)), reverse=True)
        assert ihc == [3, 2, 2, 2], (s, ihc)
    assert tot == 532, tot
    assert ssq == best, (ssq, best)
    print()
    print(f"[refine] VERIFIED  SumM={tot}  max={max(M.values())}  SumM^2={ssq}")
    print(f"[refine] distribution: { {k: dist[k] for k in sorted(dist)} }")
    print(f"[refine] gap over 790: +{ssq - 790}")

    payload = dict(
        candidate=idx, keep=kk, inh=ii, iters=iters, restarts=restarts,
        afternoon_schedule=[{str(k + 1): sorted(groups[s][k]) for k in range(4)}
                            for s in range(4)],
        member_to_codeword={str(k): v for k, v in m2c.items()},
        M={f"{i},{j}": v for (i, j), v in M.items()},
        metrics=dict(sum_M=tot, max_M=max(M.values()), sum_sq=ssq,
                     distribution={str(k): dist[k] for k in sorted(dist)},
                     lower_bound=790, gap=ssq - 790),
    )
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[refine] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
