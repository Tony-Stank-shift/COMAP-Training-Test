#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageB_polish.py — 测量并改进阶段 B 的贪心修复

问题：stageB_repair.py 的修复是逐场贪心（每场选「判据2违规数, ΔΣM²」最优的单次移动）。
      它有没有余量？余量多大？

做法：
  以贪心结果为起点，做交换型局部搜索，目标函数为字典序
      (判据 2 违规数, 改动人数 D, ΣM²)
  约束：交换只在同一场内进行（保持容量画像与判据 1）

  - 若搜出改进 => 贪心有余量，把 polish 加进算法
  - 若搜不动   => 贪心已在该邻域上局部最优，如实报告

运行： python code/stageB_polish.py [场景数]
输出： results/stageB_polish.json
"""

import copy
import itertools
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stageB_repair as B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "results", "stageB_polish.json")

N_INH = 9
N_MEMBERS = 29


def assignment_map(state):
    """state[s][m] = 组号"""
    out = []
    for groups in state:
        d = {}
        for gi, g in enumerate(groups):
            for m in g:
                d[m] = gi
        out.append(d)
    return out


def disruption(state, orig_map):
    """改动人次：某成员在某场的组号与原表不同，就计 1。"""
    D = 0
    for s, groups in enumerate(state):
        for gi, g in enumerate(groups):
            for m in g:
                if orig_map[s].get(m) != gi:
                    D += 1
    return D


def c1_ok_after_swap(state, s, m, target_g):
    """成员 m 在本场换到 target_g 后，三个上午场的组号是否仍互异。"""
    if s >= 3:
        return True
    others = []
    for ss in range(3):
        if ss == s:
            continue
        for gi, g in enumerate(state[ss]):
            if m in g:
                others.append(gi)
                break
    return target_g not in others


def swap_delta(M, groups, m1, g1, m2, g2):
    """m1: g1->g2, m2: g2->g1，返回 ΔΣM²。"""
    d = 0
    src1 = [x for x in groups[g1] if x != m1]
    src2 = [x for x in groups[g2] if x != m2]
    for x in src1:
        k = (m1, x) if m1 < x else (x, m1)
        m = M.get(k, 0)
        d += (m - 1) ** 2 - m * m
    for x in src2:
        k = (m1, x) if m1 < x else (x, m1)
        m = M.get(k, 0)
        d += (m + 1) ** 2 - m * m
    for x in src1:
        k = (m2, x) if m2 < x else (x, m2)
        m = M.get(k, 0)
        d += (m + 1) ** 2 - m * m
    for x in src2:
        k = (m2, x) if m2 < x else (x, m2)
        m = M.get(k, 0)
        d += (m - 1) ** 2 - m * m
    return d


def apply_swap(M, groups, m1, g1, m2, g2):
    for x in groups[g1]:
        if x == m1:
            continue
        k = (m1, x) if m1 < x else (x, m1)
        M[k] = M.get(k, 0) - 1
        k = (m2, x) if m2 < x else (x, m2)
        M[k] = M.get(k, 0) + 1
    for x in groups[g2]:
        if x == m2:
            continue
        k = (m1, x) if m1 < x else (x, m1)
        M[k] = M.get(k, 0) + 1
        k = (m2, x) if m2 < x else (x, m2)
        M[k] = M.get(k, 0) - 1
    groups[g1].remove(m1)
    groups[g2].remove(m2)
    groups[g1].append(m2)
    groups[g2].append(m1)
    groups[g1].sort()
    groups[g2].sort()


def disrupt_delta(orig_s, m, frm, to):
    d = 0
    if to != orig_s.get(m, None):
        d += 1
    if frm != orig_s.get(m, None):
        d -= 1
    return d


def polish(state, orig_map, max_pass=40):
    st = copy.deepcopy(state)
    M = B.co_membership(st)
    D = disruption(st, orig_map)
    Q = B.total_sq(M)
    passes = 0
    improved = True
    while improved and passes < max_pass:
        improved = False
        passes += 1
        for s, groups in enumerate(st):
            v0 = B.c2_violations(groups)
            for g1, g2 in itertools.combinations(range(len(groups)), 2):
                for m1 in list(groups[g1]):
                    for m2 in list(groups[g2]):
                        # 遍历的是快照；前面的交换可能已经移动过这两个人
                        if m1 not in groups[g1] or m2 not in groups[g2]:
                            continue
                        if s < 3:
                            if not c1_ok_after_swap(st, s, m1, g2):
                                continue
                            if not c1_ok_after_swap(st, s, m2, g1):
                                continue
                        trial = [list(g) for g in groups]
                        trial[g1].remove(m1); trial[g1].append(m2)
                        trial[g2].remove(m2); trial[g2].append(m1)
                        if B.c2_violations(trial) > v0:
                            continue
                        dq = swap_delta(M, groups, m1, g1, m2, g2)
                        dd = (disrupt_delta(orig_map[s], m1, g1, g2)
                              + disrupt_delta(orig_map[s], m2, g2, g1))
                        nD, nQ = D + dd, Q + dq
                        if (nD, nQ) < (D, Q):
                            apply_swap(M, groups, m1, g1, m2, g2)
                            D, Q = nD, nQ
                            improved = True
    return st, D, Q


def min_moves_cancel(state, m):
    """取消 m 后，把容量画像调回规范所需的最少移动次数（理论下界）。

    移除 m 只让一个组的规模 −1，而总数也 −1，所以每个失衡的场次
    恰好需要 1 次移动就能修好。于是
        最少移动次数 = 失衡场次数。
    """
    cnt = 0
    for groups in state:
        n = sum(len(g) for g in groups) - 1
        target = B.canonical_sizes(n, len(groups))
        after = sorted((len(g) - (1 if m in g else 0) for g in groups), reverse=True)
        if after != target:
            cnt += 1
    return cnt


def main():
    n_scen = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    state, _ = B.load_schedule()
    orig_map = assignment_map(state)
    base_q = B.total_sq(B.co_membership(state))
    base_dev = B.inhouse_deviation(state)
    print(f"[P] base: Sum(M^2)={base_q}, deviation={base_dev:.3f}")

    rows = []
    t_greedy = t_polish = 0.0

    for kind in ("cancel", "walkin"):
        for m in range(1, N_MEMBERS + 1):
            if len(rows) >= n_scen:
                break
            st0 = copy.deepcopy(state)
            for groups in st0:
                for g in groups:
                    if m in g:
                        g.remove(m)
                        break
            if kind == "cancel":
                t0 = time.perf_counter()
                st, moves, met = B.repair(state, remove=m)
                t_greedy += time.perf_counter() - t0
            else:
                t0 = time.perf_counter()
                st, moves, met = B.repair(st0, add=m)
                t_greedy += time.perf_counter() - t0

            B.assert_canonical(st, met["n_members"])
            d_greedy = disruption(st, orig_map)
            q_greedy = B.total_sq(B.co_membership(st))

            t0 = time.perf_counter()
            st2, d_pol, q_pol = polish(st, orig_map)
            t_polish += time.perf_counter() - t0
            B.assert_canonical(st2, met["n_members"])

            rows.append(dict(kind=kind, member=m,
                             greedy=dict(D=d_greedy, Q=q_greedy),
                             polish=dict(D=d_pol, Q=q_pol),
                             min_D=(min_moves_cancel(state, m) if kind == "cancel" else None)))
        if len(rows) >= n_scen:
            break

    # 改动人数的最优性检验（仅取消场景有干净的理论下界）
    canc = [r for r in rows if r["kind"] == "cancel"]
    if canc:
        opt_hits = sum(1 for r in canc if r["greedy"]["D"] == r["min_D"])
        print()
        print(f"[P] 取消场景 {len(canc)} 个：贪心 D 达到理论下界的有 "
              f"{opt_hits}/{len(canc)}")
        over = [(r["member"], r["greedy"]["D"], r["min_D"])
                for r in canc if r["greedy"]["D"] != r["min_D"]]
        if over:
            print(f"[P] 未达下界的场景 (member, 实际D, 理论minD): {over[:10]}")

    gains_d = [r["greedy"]["D"] - r["polish"]["D"] for r in rows]
    gains_q = [r["greedy"]["Q"] - r["polish"]["Q"] for r in rows]
    print()
    print(f"[P] scenarios = {len(rows)}")
    print(f"[P] D (改动人次) greedy : mean={statistics.mean([r['greedy']['D'] for r in rows]):.2f} "
          f"max={max(r['greedy']['D'] for r in rows)}")
    print(f"[P] D (改动人次) polish : mean={statistics.mean([r['polish']['D'] for r in rows]):.2f} "
          f"max={max(r['polish']['D'] for r in rows)}")
    print(f"[P] polish 带来的 D 改进 : total={sum(gains_d)}, improved in "
          f"{sum(1 for g in gains_d if g > 0)}/{len(rows)} scenarios")
    print(f"[P] polish 带来的 Q 改进 : total={sum(gains_q)}, improved in "
          f"{sum(1 for g in gains_q if g > 0)}/{len(rows)} scenarios")
    print(f"[P] time greedy = {t_greedy*1000:.1f} ms, polish = {t_polish*1000:.1f} ms "
          f"for {len(rows)} scenarios")

    payload = dict(n=len(rows), rows=rows,
                   summary=dict(d_gain_total=sum(gains_d), q_gain_total=sum(gains_q)))
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[P] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
