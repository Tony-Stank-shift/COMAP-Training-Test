#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_align.py — 阶段 A1（v2，修正 C1 判据）

v1 的错误：把「逐对约束」（任意两人最多 1 个坐标相同）当成了「逐人约束」
（每个人三个坐标互不相同）。题面判据 1 是**逐人**的：任何董事不得两次落入
同一位高管的讨论组。循环 Latin 方阵 L(x,y)=x+y mod 6 里只有 20 个坐标互异的
码字，29 > 20 ⇒ 任何 29-子集都不可能合法。v2 换方阵并显式加该约束。

构造：6 阶 idempotent Latin 方阵，且每个非对角格子 L(x,y) ∉ {x, y}。
      等价刻画：每行/每列的置换**只有一个不动点**，即对角元。
      36 个格子里，对角 6 个是 (x,x,x)（违反判据 1），剩 30 个全部坐标互异。
      删任意 1 个非对角格 ⇒ 29 个码字，三坐标符号计数均为 [5,5,5,5,5,4]。

验收判据（v2，含 v1 遗漏的 AC0）
    AC0  每个保留码字三坐标互不相同            ← 判据 1 逐人（v1 遗漏，blocker 根因）
    AC1  29 个码字两两 Hamming 一致位数 <= 1
    AC2  三坐标的 29-符号计数均 == [5,5,5,5,5,4]
    AC3  三坐标的 9-符号计数均 == [2,2,2,1,1,1]
    AC4  三个诱导匹配各是 9 顶点上大小 3 的匹配，9 条边两两不重复
    AC5  剩余 27 条边里有 4 个两两边不交的 (K3 u 3K2)，且逐块做形状校验（不能只数边）
    AC6  剩余 3 条边构成一个匹配
    AC7  JSON 读回后：mapping 与 inh 索引一致、可由 mapping 重建 matchings、
         label 与题面董事编号的映射存在且完整
    AC8  对最终 29 人**逐人**核验：三个上午场遇到的 3 位高管互不相同
         （不经码性质推断，直接从排组表核）

运行： python code/stageA_align.py
输出： results/stageA_align.json + 终端摘要（纯 ASCII）
"""

import itertools
import json
import os
import sys

from ortools.sat.python import cp_model

N = 6
N_INH = 9
N_KEEP = 29
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "results")

# 6 阶 idempotent Latin 方阵，非对角格 L(x,y) 不等于 x 也不等于 y
LATIN = [
    [0, 2, 1, 4, 5, 3],
    [2, 1, 3, 5, 0, 4],
    [4, 5, 2, 0, 3, 1],
    [1, 4, 5, 3, 2, 0],
    [5, 3, 0, 1, 4, 2],
    [3, 0, 4, 2, 1, 5],
]


# ------------------------------------------------------------------ 基础检查
def check_latin(L, n=N):
    assert all(sorted(r) == list(range(n)) for r in L), "rows are not permutations"
    assert all(sorted(L[r][c] for r in range(n)) == list(range(n)) for c in range(n)), \
        "columns are not permutations"
    # 每行置换只有对角一个不动点
    for r in range(n):
        assert L[r][r] == r, f"row {r} not idempotent"
        fixed = [c for c in range(n) if L[r][c] == c]
        assert fixed == [r], f"row {r} has extra fixed points: {fixed}"
    for c in range(n):
        fixed = [r for r in range(n) if L[r][c] == r]
        assert fixed == [c], f"col {c} has extra fixed points at rows {fixed}"
    print("[A1] Latin square verified: rows/cols permutations, exactly one fixed point each")


def valid_codewords(L, n=N):
    """非对角格 = 三坐标互异的码字。"""
    return [(x, y, L[x][y]) for x in range(n) for y in range(n) if x != y]


def agreement(a, b):
    return sum(1 for p, q in zip(a, b) if p == q)


# ------------------------------------------------------------------ A1 主搜索
def solve_alignment(code, max_solutions=60):
    m = cp_model.CpModel()
    n = len(code)
    keep = [m.NewBoolVar(f"k{i}") for i in range(n)]
    inh = [m.NewBoolVar(f"h{i}") for i in range(n)]
    for i in range(n):
        m.Add(inh[i] <= keep[i])
    m.Add(sum(keep) == N_KEEP)
    m.Add(sum(inh) == N_INH)
    for k in range(3):
        for s in range(N):
            idx = [i for i, c in enumerate(code) if c[k] == s]
            m.Add(sum(keep[i] for i in idx) <= 5)
            m.Add(sum(inh[i] for i in idx) >= 1)
            m.Add(sum(inh[i] for i in idx) <= 2)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 120.0
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 20261128

    out = []
    while len(out) < max_solutions:
        st = solver.Solve(m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            break
        kk = [i for i in range(n) if solver.Value(keep[i]) == 1]
        ii = [i for i in range(n) if solver.Value(inh[i]) == 1]
        # AC0 硬校验：任何被保留的码字三坐标必须互异
        bad = [code[i] for i in kk if len(set(code[i])) < 3]
        assert not bad, f"AC0 violated by CP-SAT output: {bad}"
        out.append((kk, ii))
        # 阻断当前解
        clause = []
        for i in range(n):
            clause.append(keep[i].Not() if solver.Value(keep[i]) == 1 else keep[i])
        m.AddBoolOr(clause)
    return out


# ------------------------------------------------------------------ K9 分解
def tri_edges(a, b, c):
    return [tuple(sorted(e)) for e in itertools.combinations([a, b, c], 2)]


def all_k3_3k2(V):
    blocks = []
    for t in itertools.combinations(V, 3):
        te = tri_edges(*t)
        rest = [v for v in V if v not in t]
        for e1, e2, e3 in itertools.combinations(itertools.combinations(rest, 2), 3):
            vs = list(e1) + list(e2) + list(e3)
            if len(set(vs)) == 6:
                blocks.append(frozenset(te + [e1, e2, e3]))
    return blocks


def shape_ok(block):
    """独立形状校验：度数分布 [1]*6+[2]*3，且 3 个度 2 顶点两两相邻（成三角形）。"""
    if len(block) != 6:
        return False
    deg = {}
    for a, b in block:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    if sorted(deg.values()) != [1] * 6 + [2] * 3:
        return False
    two = [v for v, d in deg.items() if d == 2]
    for a, b in itertools.combinations(two, 2):
        if tuple(sorted((a, b))) not in block:
            return False
    return True


def is_matching(edges):
    if len(edges) != 3:
        return False
    vs = [v for e in edges for v in e]
    return len(set(vs)) == 6


def find_decomposition_with_matching_leftover(remaining, blocks_list, max_nodes=200000):
    """在 remaining 里找 4 个不交 (K3 u 3K2)，要求剩余 3 条边构成匹配。"""
    by_edge = {}
    for b in blocks_list:
        for e in b:
            by_edge.setdefault(e, []).append(b)

    budget = [max_nodes]

    def rec(rem, need, acc):
        if budget[0] <= 0:
            return None
        budget[0] -= 1
        if need == 0:
            leftover = rem
            if is_matching(list(leftover)):
                return list(acc)
            return None
        pivot = min(rem)
        for b in by_edge.get(pivot, []):
            if b <= rem:
                acc.append(b)
                got = rec(rem - b, need - 1, acc)
                acc.pop()
                if got is not None:
                    return got
        return None

    return rec(frozenset(remaining), 4, [])


def matchings_from_selection(code, inh_idx):
    """三个坐标诱导的内部董事匹配。label = 在 inh_idx 升序中的位置。"""
    label_of = {ci: lab for lab, ci in enumerate(sorted(inh_idx))}
    Ms = []
    for k in range(3):
        groups = {}
        for ci in inh_idx:
            groups.setdefault(code[ci][k], []).append(label_of[ci])
        edges = []
        for s, vs in groups.items():
            assert len(vs) in (1, 2), f"coord {k} symbol {s} has {len(vs)} in-house, expect 1 or 2"
            if len(vs) == 2:
                edges.append(tuple(sorted(vs)))
        assert len(edges) == 3, f"coord {k} produced {len(edges)} pairs, expect 3"
        Ms.append(edges)
    return Ms


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    check_latin(LATIN)

    code = valid_codewords(LATIN)
    print(f"[A1] valid codewords (off-diagonal, 3 distinct coords): {len(code)}")
    # AC0 on the universe
    assert all(len(set(c)) == 3 for c in code), "AC0: universe has a codeword with repeated coord"

    for k in range(3):
        cnt = sorted((sum(1 for c in code if c[k] == s) for s in range(N)), reverse=True)
        assert cnt == [5] * 6, (k, cnt)
    print("[A1] full 30: each coord has every symbol exactly 5 times  (drop 1 -> [5,5,5,5,5,4])")

    # AC1 on the universe
    mx = max(agreement(a, b) for a, b in itertools.combinations(code, 2))
    assert mx == 1, f"pairwise agreement on universe = {mx}"
    print(f"[A1] pairwise agreement on the 30 = {mx}  (any subset inherits it)")

    cands = solve_alignment(code)
    print(f"[A1] CP-SAT returned {len(cands)} candidate (keep, in-house) selections")
    if not cands:
        print("[A1] FAIL: no candidate")
        return 1

    V = list(range(N_INH))
    blocks = [b for b in all_k3_3k2(V) if shape_ok(b)]
    all_edges = set(itertools.combinations(V, 2))
    print(f"[A1] K9 blocks of type (K3 u 3K2), shape-verified: {len(blocks)}")

    winner = None
    for turn, (kk, ii) in enumerate(cands, 1):
        Ms = matchings_from_selection(code, ii)
        used = [tuple(sorted(e)) for m in Ms for e in m]
        if len(set(used)) != 9:
            continue
        remaining = all_edges - set(used)
        if len(remaining) != 27:
            continue
        sol = find_decomposition_with_matching_leftover(remaining, blocks)
        if sol is None:
            print(f"[A1] candidate {turn}: no decomposition with matching leftover")
            continue
        used4 = [e for b in sol for e in b]
        leftover = sorted(remaining - set(used4))
        winner = dict(keep=kk, inh=ii, Ms=Ms, blocks=sol, leftover=leftover)
        print(f"[A1] candidate {turn}: DECOMPOSITION FOUND (leftover is a matching)")
        break

    if winner is None:
        print("[A1] FAIL: exhausted candidates")
        return 1

    kk, ii = winner["keep"], winner["inh"]

    # ---------------------------------------------------------------- AC0
    for ci in kk:
        assert len(set(code[ci])) == 3, f"AC0 fail: {code[ci]}"
    print("[A1] AC0 ok: every kept codeword has 3 distinct coordinates (= 判据 1 逐人)")

    # ---------------------------------------------------------------- AC2 / AC3
    for k in range(3):
        tot = sorted((sum(1 for ci in kk if code[ci][k] == s) for s in range(N)), reverse=True)
        assert tot == [5, 5, 5, 5, 5, 4], (k, tot)
        inb = sorted((sum(1 for ci in ii if code[ci][k] == s) for s in range(N)), reverse=True)
        assert inb == [2, 2, 2, 1, 1, 1], (k, inb)
    print("[A1] AC2 ok: 29-codeword symbol counts = [5,5,5,5,5,4] on all 3 coords")
    print("[A1] AC3 ok:  9-codeword symbol counts = [2,2,2,1,1,1] on all 3 coords")

    # ---------------------------------------------------------------- AC1 (on the 29)
    mx29 = max(agreement(code[a], code[b]) for a, b in itertools.combinations(kk, 2))
    assert mx29 == 1, f"AC1 fail on the 29: max agreement = {mx29}"
    print("[A1] AC1 ok: the 29 codewords pairwise agreement = 1 (checked directly on the 29)")

    # ---------------------------------------------------------------- AC4
    Ms = winner["Ms"]
    for k, m in enumerate(Ms):
        assert is_matching(m), f"AC4 fail: coord {k} pairs {m} not a matching"
    usedM = [tuple(sorted(e)) for m in Ms for e in m]
    assert len(set(usedM)) == 9, "AC4 fail: morning matchings share an edge"
    print("[A1] AC4 ok: 3 matchings of size 3, pairwise edge-disjoint")

    # ---------------------------------------------------------------- AC5
    sol = winner["blocks"]
    assert len(sol) == 4
    for b in sol:
        assert shape_ok(b), f"AC5 fail: block {sorted(b)} is not K3 u 3K2"
    used4 = [e for b in sol for e in b]
    assert len(used4) == 24 and len(set(used4)) == 24, "AC5 fail: blocks overlap"
    assert not (set(used4) & set(usedM)), "AC5 fail: afternoon overlaps morning"
    print("[A1] AC5 ok: 4 pairwise edge-disjoint (K3 u 3K2), each shape-verified")

    # ---------------------------------------------------------------- AC6
    leftover = winner["leftover"]
    assert is_matching(leftover), f"AC6 fail: leftover {leftover} not a matching"
    assert not (set(map(tuple, leftover)) & set(usedM)), "AC6 fail: leftover in morning"
    assert len(set(usedM) | set(used4) | set(map(tuple, leftover))) == 36
    print(f"[A1] AC6 ok: leftover 3 edges = {leftover} (matching), 9+24+3=36 covers K9")

    # ---------------------------------------------------------------- 人员编号映射
    inhouse_members = list(range(1, 10))         # 题面 1-9
    external_members = list(range(10, 30))       # 题面 10-29
    label_to_member = {lab: inhouse_members[lab] for lab in range(N_INH)}
    ext_sel = [ci for ci in kk if ci not in set(ii)]
    assert len(ext_sel) == 20
    member_to_codeword = {}
    for lab in range(N_INH):
        member_to_codeword[label_to_member[lab]] = list(code[sorted(ii)[lab]])
    for j, ci in enumerate(ext_sel):
        member_to_codeword[external_members[j]] = list(code[ci])

    # ---------------------------------------------------------------- AC8 逐人核验
    for m in range(1, 30):
        offs = member_to_codeword[m]
        assert len(set(offs)) == 3, f"AC8 fail: member {m} meets an officer twice: {offs}"
    print("[A1] AC8 ok: all 29 members meet 3 DISTINCT officers (per-person check)")

    # 上午排组表
    morning = []
    for s in range(3):
        groups = {}
        for m in range(1, 30):
            groups.setdefault(member_to_codeword[m][s], []).append(m)
        sizes = sorted((len(v) for v in groups.values()), reverse=True)
        assert sizes == [5, 5, 5, 5, 5, 4], f"session {s+1} sizes {sizes}"
        morning.append({int(o): sorted(v) for o, v in sorted(groups.items())})
    print("[A1] morning: 3 sessions, each 6 groups with sizes [5,5,5,5,5,4]")

    # ---------------------------------------------------------------- 落盘 + AC7
    payload = dict(
        latin=LATIN,
        universe_size=len(code),
        keep=kk, inh=ii,
        inhouse_label_to_codeword={lab: list(code[sorted(ii)[lab]]) for lab in range(N_INH)},
        label_to_member={str(lab): label_to_member[lab] for lab in range(N_INH)},
        member_to_codeword={str(m): member_to_codeword[m] for m in range(1, 30)},
        morning_schedule=morning,
        morning_matchings=[[list(e) for e in m] for m in Ms],
        afternoon_blocks=[[list(e) for e in sorted(b)] for b in sol],
        never_meet=[list(e) for e in leftover],
    )
    path = os.path.join(OUT_DIR, "stageA_align.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    # AC7：读回校验
    with open(path, encoding="utf-8") as fh:
        back = json.load(fh)
    assert len(back["label_to_member"]) == N_INH
    assert sorted(back["label_to_member"].values()) == inhouse_members
    assert sorted(int(k) for k in back["member_to_codeword"]) == list(range(1, 30))
    for lab in range(N_INH):
        assert back["inhouse_label_to_codeword"][str(lab)] == list(code[sorted(ii)[lab]]), \
            "AC7 fail: label->codeword mapping inconsistent with inh indices"
        assert back["member_to_codeword"][str(label_to_member[lab])] == \
            back["inhouse_label_to_codeword"][str(lab)], "AC7 fail: two mappings disagree"
    # 由 mapping 独立重建 matchings
    rebuilt = []
    for k in range(3):
        groups = {}
        for lab in range(N_INH):
            groups.setdefault(back["inhouse_label_to_codeword"][str(lab)][k], []).append(lab)
        rebuilt.append([tuple(sorted(v)) for v in groups.values() if len(v) == 2])
    assert rebuilt == [sorted(m) for m in Ms], "AC7 fail: matchings not reproducible from mapping"
    print("[A1] AC7 ok: JSON round-trip verified, mappings consistent, matchings reproducible")
    print(f"[A1] written to {path}")

    print()
    print("[A1] member -> (officer in morning session 1/2/3):")
    for m in range(1, 30):
        tag = "in-house" if m <= 9 else "external"
        print(f"      {m:>2} [{tag:<8}] {member_to_codeword[m]}")
    print()
    print("[A1] morning matchings (in-house pairs):", Ms)
    print("[A1] afternoon blocks:", [[list(e) for e in sorted(b)] for b in sol])
    print("[A1] never meet (in-house labels):", leftover)
    return 0


if __name__ == "__main__":
    sys.exit(main())
