#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageA_align.py — 阶段 A1（v3）

v1 blocker：把「逐对约束」误当「逐人约束」。题面判据 1 是逐人的
（每位董事三场所遇高管互不相同）。循环 Latin 方阵里三坐标互异的格子只有 20 个，
29 > 20 ⇒ 任何 29-子集都不合法。

v2 修了方阵，但证据链仍有缺口（第三方检测 F4/F5/F6/F8），v3 补齐：
  F4  AC7 读回原先只校验 in-house 映射，其余字段损坏可静默通过 → 改为全字段校验
  F5  AC8 与 AC0 是同义反复 → 改为读 morning_schedule 独立核，并降级表述
  F6  CP-SAT 未约束 2-A 的「4 人组恰 1 名内部董事」→ 加进模型
  F8  officer 索引 0..5 与题面 1..6 无映射 → 落盘 officer_index_to_number

验收判据
  AC0  每个保留码字三坐标互不相同（判据 1 逐人）
  AC1  29 个码字两两 Hamming 一致位数 <= 1
  AC2  三坐标 29-符号计数均 [5,5,5,5,5,4]
  AC3  三坐标 9-符号计数均 [2,2,2,1,1,1]，且每场 4 人组恰 1 名内部董事（2-A 最小偏差）
  AC4  三个诱导匹配各为 9 顶点上大小 3 的匹配，9 边两两不重复
  AC5  剩余 27 边含 4 个两两边不交的 (K3 u 3K2)，逐块形状校验
  AC6  剩余 3 边构成匹配
  AC7  JSON 读回后全字段一致
  AC8  由 morning_schedule 逐人核验三场所遇高管互不相同（管道检查，非独立数学证据）

运行： python code/stageA_align.py
输出： results/stageA_align.json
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

LATIN = [
    [0, 2, 1, 4, 5, 3],
    [2, 1, 3, 5, 0, 4],
    [4, 5, 2, 0, 3, 1],
    [1, 4, 5, 3, 2, 0],
    [5, 3, 0, 1, 4, 2],
    [3, 0, 4, 2, 1, 5],
]


def check_latin(L, n=N):
    assert all(sorted(r) == list(range(n)) for r in L), "rows not permutations"
    assert all(sorted(L[r][c] for r in range(n)) == list(range(n)) for c in range(n)), \
        "columns not permutations"
    for r in range(n):
        assert [c for c in range(n) if L[r][c] == c] == [r], f"row {r} fixed points"
    for c in range(n):
        assert [r for r in range(n) if L[r][c] == r] == [c], f"col {c} fixed points"


def valid_codewords(L, n=N):
    return [(x, y, L[x][y]) for x in range(n) for y in range(n) if x != y]


def agreement(a, b):
    return sum(1 for p, q in zip(a, b) if p == q)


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
            tot = sum(keep[i] for i in idx)
            inb = sum(inh[i] for i in idx)
            m.Add(tot <= 5)
            m.Add(inb >= 1)
            m.Add(inb <= 2)
            # F6：2-A 最小偏差 —— 人数为 4 的组必须恰有 1 名内部董事
            is4 = m.NewBoolVar(f"is4_{k}_{s}")
            m.Add(tot == 4).OnlyEnforceIf(is4)
            m.Add(tot != 4).OnlyEnforceIf(is4.Not())
            m.Add(inb == 1).OnlyEnforceIf(is4)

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
        bad = [code[i] for i in kk if len(set(code[i])) < 3]
        assert not bad, f"AC0 violated by CP-SAT output: {bad}"
        out.append((kk, ii))
        m.AddBoolOr([keep[i].Not() if solver.Value(keep[i]) == 1 else keep[i]
                     for i in range(n)])
    return out


def tri_edges(a, b, c):
    return [tuple(sorted(e)) for e in itertools.combinations([a, b, c], 2)]


def all_k3_3k2(V):
    blocks = []
    for t in itertools.combinations(V, 3):
        te = tri_edges(*t)
        rest = [v for v in V if v not in t]
        for e1, e2, e3 in itertools.combinations(itertools.combinations(rest, 2), 3):
            if len(set(list(e1) + list(e2) + list(e3))) == 6:
                blocks.append(frozenset(te + [e1, e2, e3]))
    return blocks


def shape_ok(block):
    if len(block) != 6:
        return False
    deg = {}
    for a, b in block:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    if sorted(deg.values()) != [1] * 6 + [2] * 3:
        return False
    two = [v for v, d in deg.items() if d == 2]
    return all(tuple(sorted((a, b))) in block
               for a, b in itertools.combinations(two, 2))


def is_matching(edges):
    if len(edges) != 3:
        return False
    vs = [v for e in edges for v in e]
    return len(set(vs)) == 6


def find_decomposition(remaining, blocks_list, max_nodes=300000):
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
            return list(acc) if is_matching(list(rem)) else None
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
    label_of = {ci: lab for lab, ci in enumerate(sorted(inh_idx))}
    Ms = []
    for k in range(3):
        groups = {}
        for ci in inh_idx:
            groups.setdefault(code[ci][k], []).append(label_of[ci])
        edges = []
        for s, vs in groups.items():
            assert len(vs) in (1, 2), f"coord {k} sym {s}: {len(vs)} in-house"
            if len(vs) == 2:
                edges.append(tuple(sorted(vs)))
        assert len(edges) == 3, f"coord {k}: {len(edges)} pairs"
        Ms.append(edges)
    return Ms


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    check_latin(LATIN)
    print("[A1] Latin square verified: permutations, exactly one fixed point each")

    code = valid_codewords(LATIN)
    assert len(code) == 30
    assert all(len(set(c)) == 3 for c in code), "AC0: universe violation"
    for k in range(3):
        cnt = sorted((sum(1 for c in code if c[k] == s) for s in range(N)), reverse=True)
        assert cnt == [5] * 6, (k, cnt)
    assert max(agreement(a, b) for a, b in itertools.combinations(code, 2)) == 1
    print("[A1] 30 valid codewords: 3 distinct coords, pairwise agreement 1, "
          "each symbol 5x per coord")

    cands = solve_alignment(code)
    print(f"[A1] CP-SAT returned {len(cands)} candidates")
    if not cands:
        print("[A1] FAIL: no candidate")
        return 1

    V = list(range(N_INH))
    blocks = [b for b in all_k3_3k2(V) if shape_ok(b)]
    all_edges = set(itertools.combinations(V, 2))

    winner = None
    for turn, (kk, ii) in enumerate(cands, 1):
        Ms = matchings_from_selection(code, ii)
        used = [tuple(sorted(e)) for mm in Ms for e in mm]
        if len(set(used)) != 9:
            continue
        remaining = all_edges - set(used)
        if len(remaining) != 27:
            continue
        sol = find_decomposition(remaining, blocks)
        if sol is None:
            continue
        used4 = [e for b in sol for e in b]
        winner = dict(keep=kk, inh=ii, Ms=Ms, blocks=sol,
                      leftover=sorted(remaining - set(used4)))
        print(f"[A1] candidate {turn}: DECOMPOSITION FOUND")
        break

    if winner is None:
        print("[A1] FAIL: exhausted candidates")
        return 1

    kk, ii, Ms, sol, leftover = (winner["keep"], winner["inh"], winner["Ms"],
                                 winner["blocks"], winner["leftover"])

    for ci in kk:
        assert len(set(code[ci])) == 3, f"AC0 fail: {code[ci]}"
    print("[A1] AC0 ok: every kept codeword has 3 distinct coords (per-person C1)")

    for k in range(3):
        tot = sorted((sum(1 for ci in kk if code[ci][k] == s) for s in range(N)), reverse=True)
        assert tot == [5, 5, 5, 5, 5, 4], (k, tot)
        inb = sorted((sum(1 for ci in ii if code[ci][k] == s) for s in range(N)), reverse=True)
        assert inb == [2, 2, 2, 1, 1, 1], (k, inb)
    print("[A1] AC2 ok: 29-符号计数 [5,5,5,5,5,4] on all coords")
    print("[A1] AC3 ok:  9-符号计数 [2,2,2,1,1,1] on all coords")

    assert max(agreement(code[a], code[b]) for a, b in itertools.combinations(kk, 2)) == 1
    print("[A1] AC1 ok: pairwise agreement on the 29 = 1")

    for k, mm in enumerate(Ms):
        assert is_matching(mm), f"AC4 fail coord {k}"
    assert len({tuple(sorted(e)) for mm in Ms for e in mm}) == 9
    print("[A1] AC4 ok: 3 matchings of size 3, edge-disjoint")

    assert len(sol) == 4 and all(shape_ok(b) for b in sol)
    used4 = [e for b in sol for e in b]
    assert len(used4) == 24 and len(set(used4)) == 24
    assert not (set(used4) & {tuple(sorted(e)) for mm in Ms for e in mm})
    print("[A1] AC5 ok: 4 pairwise edge-disjoint (K3 u 3K2), shape-verified")

    assert is_matching(leftover)
    assert len({tuple(sorted(e)) for mm in Ms for e in mm}
               | set(used4) | set(map(tuple, leftover))) == 36
    print(f"[A1] AC6 ok: leftover {leftover} is a matching; 9+24+3=36 covers K9")

    # ---------------- 人员编号 & 上午排组表
    inhouse_members = list(range(1, 10))
    external_members = list(range(10, 30))
    label_to_member = {lab: inhouse_members[lab] for lab in range(N_INH)}
    ext_sel = [ci for ci in kk if ci not in set(ii)]
    assert len(ext_sel) == 20
    member_to_codeword = {}
    for lab in range(N_INH):
        member_to_codeword[label_to_member[lab]] = list(code[sorted(ii)[lab]])
    for j, ci in enumerate(ext_sel):
        member_to_codeword[external_members[j]] = list(code[ci])
    officer_of = {o: o + 1 for o in range(N)}          # F8

    morning = []
    for s in range(3):
        groups = {}
        for mem in range(1, 30):
            groups.setdefault(member_to_codeword[mem][s], []).append(mem)
        sizes = sorted((len(v) for v in groups.values()), reverse=True)
        assert sizes == [5, 5, 5, 5, 5, 4], f"session {s+1} sizes {sizes}"
        ih_by = {o: sum(1 for x in v if x <= 9) for o, v in groups.items()}
        four = [o for o, v in groups.items() if len(v) == 4]
        assert len(four) == 1
        assert ih_by[four[0]] == 1, (
            f"session {s+1}: 4-person group has {ih_by[four[0]]} in-house; "
            "2-A min deviation requires 1")
        assert sorted(ih_by.values(), reverse=True) == [2, 2, 2, 1, 1, 1]
        morning.append({officer_of[o]: sorted(v) for o, v in sorted(groups.items())})
    print("[A1] morning built: 3x6 groups, sizes [5,5,5,5,5,4], in-house [2,2,2,1,1,1], "
          "size-4 group has 1 in-house")

    # ---------------- AC8（读排组表；管道检查，非独立数学证据）
    for mem in range(1, 30):
        offs = []
        for s in range(3):
            hit = [o for o, vs in morning[s].items() if mem in vs]
            assert len(hit) == 1, f"AC8 fail: member {mem} in {len(hit)} groups of session {s+1}"
            offs.append(hit[0])
        assert len(set(offs)) == 3, f"AC8 fail: member {mem} meets officer twice: {offs}"
    print("[A1] AC8 ok: from morning_schedule, all 29 members meet 3 DISTINCT officers")
    print("[A1]      (plumbing check on the schedule, NOT independent math evidence; "
          "AC0 is that)")

    # ---------------- 落盘
    payload = dict(
        latin=LATIN,
        universe_size=len(code),
        keep=kk, inh=ii,
        officer_index_to_number={str(o): o + 1 for o in range(N)},
        inhouse_label_to_codeword={lab: list(code[sorted(ii)[lab]]) for lab in range(N_INH)},
        label_to_member={str(lab): label_to_member[lab] for lab in range(N_INH)},
        member_to_codeword={str(m): member_to_codeword[m] for m in range(1, 30)},
        morning_schedule=[{str(o): v for o, v in day.items()} for day in morning],
        morning_matchings=[[list(e) for e in mm] for mm in Ms],
        morning_matchings_member=[[[label_to_member[a], label_to_member[b]] for a, b in mm]
                                  for mm in Ms],
        afternoon_blocks=[[list(e) for e in sorted(b)] for b in sol],
        afternoon_blocks_member=[[[label_to_member[a], label_to_member[b]] for a, b in sorted(b)]
                                 for b in sol],
        never_meet=[list(e) for e in leftover],
        never_meet_member=[[label_to_member[a], label_to_member[b]] for a, b in leftover],
    )
    path = os.path.join(OUT_DIR, "stageA_align.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    # ---------------- AC7：全字段读回校验
    with open(path, encoding="utf-8") as fh:
        back = json.load(fh)
    assert back["latin"] == LATIN, "AC7 fail: latin"
    assert back["universe_size"] == len(code), "AC7 fail: universe_size"
    assert back["keep"] == kk, "AC7 fail: keep"
    assert back["inh"] == ii, "AC7 fail: inh"
    assert back["officer_index_to_number"] == {str(o): o + 1 for o in range(N)}, \
        "AC7 fail: officer mapping"
    assert back["never_meet"] == [list(e) for e in leftover], "AC7 fail: never_meet"
    assert back["never_meet_member"] == [[label_to_member[a], label_to_member[b]]
                                         for a, b in leftover], "AC7 fail: never_meet_member"
    assert [[list(e) for e in mm] for mm in back["morning_matchings"]] == \
        [[list(e) for e in mm] for mm in Ms], "AC7 fail: morning_matchings"
    assert sorted(sorted([list(e) for e in b]) for b in back["afternoon_blocks"]) == \
        sorted(sorted([list(e) for e in b]) for b in sol), "AC7 fail: afternoon_blocks"
    assert [[{int(o): v for o, v in day.items()}] for day in back["morning_schedule"]] == \
        [[day] for day in morning], "AC7 fail: morning_schedule"
    for lab in range(N_INH):
        assert back["inhouse_label_to_codeword"][str(lab)] == list(code[sorted(ii)[lab]]), \
            "AC7 fail: label->codeword"
        assert back["member_to_codeword"][str(label_to_member[lab])] == \
            back["inhouse_label_to_codeword"][str(lab)], "AC7 fail: two mappings disagree"
    for j, ci in enumerate(ext_sel):
        assert back["member_to_codeword"][str(external_members[j])] == list(code[ci]), \
            "AC7 fail: external member mapping"
    assert sorted(int(k) for k in back["member_to_codeword"]) == list(range(1, 30))
    rebuilt = []
    for k in range(3):
        groups = {}
        for lab in range(N_INH):
            groups.setdefault(back["inhouse_label_to_codeword"][str(lab)][k], []).append(lab)
        rebuilt.append([tuple(sorted(v)) for v in groups.values() if len(v) == 2])
    assert rebuilt == [sorted(mm) for mm in Ms], "AC7 fail: matchings not reproducible"
    # N1：三个派生字段也必须校验，否则「全字段」是虚假声明
    assert back["label_to_member"] == {str(lab): label_to_member[lab]
                                       for lab in range(N_INH)}, "AC7 fail: label_to_member"
    assert back["morning_matchings_member"] == \
        [[[label_to_member[a], label_to_member[b]] for a, b in mm] for mm in Ms], \
        "AC7 fail: morning_matchings_member"
    assert [[sorted([int(x), int(y)]) for x, y in b]
            for b in back["afternoon_blocks_member"]] == \
        [[sorted([label_to_member[a], label_to_member[b]]) for a, b in sorted(b)]
         for b in sol], "AC7 fail: afternoon_blocks_member"
    print("[A1] AC7 ok: full round-trip verified (core + derived fields)")
    print(f"[A1] written to {path}")

    print()
    print("[A1] member -> (officer 1..6 in morning session 1/2/3):")
    for mem in range(1, 30):
        tag = "in-house" if mem <= 9 else "external"
        print(f"      {mem:>2} [{tag:<8}] "
              f"{[officer_of[o] for o in member_to_codeword[mem]]}")
    print()
    print("[A1] morning matchings (in-house, member numbers):",
          [[[label_to_member[a], label_to_member[b]] for a, b in mm] for mm in Ms])
    print("[A1] never meet (member numbers):",
          [[label_to_member[a], label_to_member[b]] for a, b in leftover])
    return 0


if __name__ == "__main__":
    sys.exit(main())
