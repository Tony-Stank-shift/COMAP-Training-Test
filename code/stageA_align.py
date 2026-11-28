#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_align.py — 阶段 A1：把「码层」与「内部董事层」对齐

目标（O1）：在 TD(3,6) 的 36 个码字中，同时选出
    - 29 个「保留」码字        （= 全部董事）
    - 其中 9 个「内部董事」码字
  使得
    (i)   每个坐标上 29 个码字的符号计数恰为 {5,5,5,5,5,4}（= 每场组容量）
    (ii)  每个坐标上 9 个内部董事码字的符号计数恰为 {2,2,2,1,1,1}
    (iii) 三个坐标诱导出的内部董事配对集合，可补成 K9 的完整分解：
          4 个 (K3 ∪ 3K2) 属于下午场，剩余 3 条边 = 永不同组的 3 对

验收判据（第三方检测用）
    AC1  29 个码字两两 Hamming 一致位数 <= 1（由 TD 性质保证，需断言）
    AC2  三坐标的 29-符号计数均 == [5,5,5,5,5,4]
    AC3  三坐标的 9-符号计数均 == [2,2,2,1,1,1]
    AC4  三个诱导匹配各自是 9 个顶点上的大小 3 匹配，且边两两不重复
    AC5  剩余 27 条边中存在 4 个两两不交的 (K3 ∪ 3K2)
    AC6  剩余 3 条边构成一个匹配（= 永不同组的 3 对，且都在内部董事之间）
    AC7  全部产物写入 JSON，可由 verify 脚本独立复核

运行： python code/stageA_align.py
输出： code/output/stageA_align.json + 终端摘要（纯 ASCII）
"""

import itertools
import json
import os
import sys

from ortools.sat.python import cp_model

N = 6
N_INH = 9
N_KEEP = 29
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")


# ------------------------------------------------------------------ 构造 TD(3,6)
def build_td36(n=N):
    """码字 (x, y, (x+y) mod n)，共 36 个，两两一致位数 <= 1。"""
    return [(x, y, (x + y) % n) for x in range(n) for y in range(n)]


def agreement(a, b):
    return sum(1 for p, q in zip(a, b) if p == q)


# ------------------------------------------------------------------ A1 主搜索
def solve_alignment(code, max_solutions=40):
    """用 CP-SAT 选出 (keep, inh)，返回候选列表。"""
    m = cp_model.CpModel()
    keep = [m.NewBoolVar(f"keep_{i}") for i in range(len(code))]
    inh = [m.NewBoolVar(f"inh_{i}") for i in range(len(code))]

    for i in range(len(code)):
        m.Add(inh[i] <= keep[i])

    m.Add(sum(keep) == N_KEEP)
    m.Add(sum(inh) == N_INH)

    for k in range(3):
        for s in range(N):
            idx = [i for i, c in enumerate(code) if c[k] == s]
            # (i) 总量 <= 5（总和 29、6 个符号 => 恰有一个为 4）
            m.Add(sum(keep[i] for i in idx) <= 5)
            # (ii) 内部董事 1..2（总和 9、6 个符号 => 恰有三个为 2）
            m.Add(sum(inh[i] for i in idx) >= 1)
            m.Add(sum(inh[i] for i in idx) <= 2)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 60.0
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 20261128

    out = []
    hint_guard = 0
    while len(out) < max_solutions:
        status = solver.Solve(m)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        kk = [i for i in range(len(code)) if solver.Value(keep[i]) == 1]
        ii = [i for i in range(len(code)) if solver.Value(inh[i]) == 1]
        out.append((kk, ii))
        if len(out) >= max_solutions:
            break
        # 阻断当前解（至少一个 inh 翻转）
        m.AddBoolOr([inh[i].Not() if solver.Value(inh[i]) == 1 else inh[i] for i in ii]
                    + [keep[i].Not() if solver.Value(keep[i]) == 1 else keep[i]
                       for i in kk if i not in ii])
        hint_guard += 1
        if hint_guard > 400:
            break
    return out


# ------------------------------------------------------------------ K9 分解
def tri_edges(a, b, c):
    return [tuple(sorted(e)) for e in itertools.combinations([a, b, c], 2)]


def all_k3_3k2(V):
    """枚举 9 个顶点上全部 (K3 ∪ 3K2) 块。"""
    blocks = []
    for t in itertools.combinations(V, 3):
        te = tri_edges(*t)
        rest = [v for v in V if v not in t]
        for e1, e2, e3 in itertools.combinations(itertools.combinations(rest, 2), 3):
            vs = list(e1) + list(e2) + list(e3)
            if len(set(vs)) == 6:
                blocks.append(frozenset(te + [e1, e2, e3]))
    return blocks


def decompose_four(remaining, blocks_list):
    """在 remaining 里找 4 个两两不交的 (K3 ∪ 3K2)。深度仅 4，很快。"""
    by_edge = {}
    for b in blocks_list:
        for e in b:
            by_edge.setdefault(e, []).append(b)

    def rec(rem, need):
        if need == 0:
            return []
        pivot = min(rem)
        for b in by_edge.get(pivot, []):
            if b <= rem:
                got = rec(rem - b, need - 1)
                if got is not None:
                    return [b] + got
        return None

    return rec(frozenset(remaining), 4)


def matchings_from_keep(code, inh, label_of):
    """三个坐标诱导的内部董事匹配（每条边 = 同坐标的一对）。"""
    Ms = []
    for k in range(3):
        groups = {}
        for i in inh:
            groups.setdefault(code[i][k], []).append(label_of[i])
        edges = []
        for s, vs in groups.items():
            assert len(vs) in (1, 2), ("in-house per officer must be 1 or 2", k, s, vs)
            if len(vs) == 2:
                edges.append(tuple(sorted(vs)))
        assert len(edges) == 3, ("need exactly 3 pairs per coordinate", k, edges)
        Ms.append(edges)
    return Ms


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    code = build_td36()

    # AC1：TD 性质
    mx = max(agreement(a, b) for a, b in itertools.combinations(code, 2))
    assert mx == 1, f"TD property broken: max agreement = {mx}"
    print(f"[A1] TD(3,{N}) built: {len(code)} codewords, max agreement = {mx}  (AC1 ok)")

    cands = solve_alignment(code)
    print(f"[A1] CP-SAT returned {len(cands)} candidate (keep, in-house) sets")
    if not cands:
        print("[A1] FAIL: no alignment candidate found")
        return 1

    V = list(range(N_INH))
    blocks = all_k3_3k2(V)
    all_edges = set(itertools.combinations(V, 2))
    print(f"[A1] K9 blocks of type (K3 u 3K2): {len(blocks)}")

    winner = None
    tried = 0
    for kk, ii in cands:
        tried += 1
        label_of = {code_idx: lab for lab, code_idx in enumerate(sorted(ii))}
        try:
            Ms = matchings_from_keep(code, ii, label_of)
        except AssertionError as exc:
            print(f"[A1] candidate {tried}: rejected ({exc})")
            continue
        used = [tuple(sorted(e)) for m in Ms for e in m]
        if len(set(used)) != 9:
            print(f"[A1] candidate {tried}: morning matchings share an edge, reject")
            continue
        remaining = all_edges - set(used)
        assert len(remaining) == 27

        sol = decompose_four(remaining, blocks)
        if sol is None:
            print(f"[A1] candidate {tried}: no 4-block decomposition of the remaining 27 edges")
            continue

        used4 = [e for b in sol for e in b]
        leftover = remaining - set(used4)
        winner = dict(keep=kk, inh=ii, Ms=Ms, blocks=sol,
                      leftover=sorted(leftover), label_of=label_of)
        print(f"[A1] candidate {tried}: DECOMPOSITION FOUND")
        break

    if winner is None:
        print(f"[A1] FAIL: tried {tried} candidates, none decomposes")
        return 1

    # ------------------------------------------------ AC2 / AC3 / AC4 / AC5 / AC6
    kk, ii = winner["keep"], winner["inh"]
    for k in range(3):
        tot = sorted((sum(1 for i in kk if code[i][k] == s) for s in range(N)), reverse=True)
        assert tot == [5, 5, 5, 5, 5, 4], (k, tot)
        inb = sorted((sum(1 for i in ii if code[i][k] == s) for s in range(N)), reverse=True)
        assert inb == [2, 2, 2, 1, 1, 1], (k, inb)
    print("[A1] AC2 ok: 29-codeword symbol counts = [5,5,5,5,5,4] on all 3 coords")
    print("[A1] AC3 ok:  9-codeword symbol counts = [2,2,2,1,1,1] on all 3 coords")

    Ms = winner["Ms"]
    for k, m in enumerate(Ms):
        vs = [v for e in m for v in e]
        assert len(set(vs)) == 6, ("matching must cover 6 distinct vertices", k, m)
    usedM = [tuple(sorted(e)) for m in Ms for e in m]
    assert len(set(usedM)) == 9, "morning matchings must be edge-disjoint"
    print("[A1] AC4 ok: 3 matchings of size 3, pairwise edge-disjoint")

    sol = winner["blocks"]
    used4 = [e for b in sol for e in b]
    assert len(used4) == 24 and len(set(used4)) == 24
    assert len(sol) == 4
    print("[A1] AC5 ok: 4 pairwise edge-disjoint (K3 u 3K2) blocks")

    leftover = winner["leftover"]
    assert len(leftover) == 3 and len({v for e in leftover for v in e}) == 6
    print(f"[A1] AC6 ok: leftover 3 edges = {leftover} (a matching => 3 pairs never meet)")

    # ------------------------------------------------ 落盘
    payload = dict(
        code=code,
        keep=kk, inh=ii,
        inhouse_label_to_codeword={lab: list(code[ci])
                                  for lab, ci in enumerate(sorted(ii))},
        morning_matchings=[[list(e) for e in m] for m in Ms],
        afternoon_blocks=[[list(e) for e in sorted(b)] for b in sol],
        never_meet=[list(e) for e in leftover],
        coord_total_counts=[sorted((sum(1 for i in kk if code[i][k] == s)
                                    for s in range(N)), reverse=True) for k in range(3)],
        coord_inhouse_counts=[sorted((sum(1 for i in ii if code[i][k] == s)
                                      for s in range(N)), reverse=True) for k in range(3)],
    )
    path = os.path.join(OUT_DIR, "stageA_align.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[A1] AC7 ok: written to {path}")

    print()
    print("[A1] in-house label -> codeword (officer in session 1/2/3):")
    for lab in sorted(payload["inhouse_label_to_codeword"]):
        print(f"      in-house {lab}: {payload['inhouse_label_to_codeword'][lab]}")
    print("[A1] morning matchings:", Ms)
    print("[A1] afternoon blocks :", [[list(e) for e in sorted(b)] for b in sol])
    print("[A1] never meet       :", leftover)
    return 0


if __name__ == "__main__":
    sys.exit(main())
