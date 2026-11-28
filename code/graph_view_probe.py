#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
graph_view_probe.py — 图论 / 编码论视角的结构探查（v2）

v1 的错误：part_a 用循环 Latin 方阵 L(x,y)=x+y mod 6，只检查了「两两一致位数」，
没有检查「每个人三坐标互异」。那个方阵里三坐标互异的格子只有 20 个，
所以它产出的 29 个码字里有 11 个违反判据 1，脚本却照样 exit 0。
v2 换成「每行只有一个不动点」的方阵，并把逐人检查作为硬断言。

A. 上午层 = q 元码
   36 格 → 弃对角 6 格（(x,x,x)，违反判据 1）→ 30 个合法码字
   → 删 1 个 → 29 个码字，三坐标计数均 [5,5,5,5,5,4]
B. 下午层 = Singleton 界：4^2 = 16 < 29 ⇒ 必然存在配对同组 >= 2 次
C. 内部董事层 = K9 - 3e 的分解（这里给的是一个**示例性**构造；
   正式排程用的是 code/stageA_align.py 找出的另一套，见 results/）

运行： python code/graph_view_probe.py
依赖： 仅标准库
输出： 纯 ASCII
"""

import itertools

N = 6
N_INH = 9

# 6 阶 idempotent Latin 方阵，非对角格 L(x,y) 不等于 x 也不等于 y
LATIN = [
    [0, 2, 1, 4, 5, 3],
    [2, 1, 3, 5, 0, 4],
    [4, 5, 2, 0, 3, 1],
    [1, 4, 5, 3, 2, 0],
    [5, 3, 0, 1, 4, 2],
    [3, 0, 4, 2, 1, 5],
]


def agreement(a, b):
    return sum(1 for p, q in zip(a, b) if p == q)


# ---------------------------------------------------------------- A
def part_a():
    # 1) 验证方阵
    assert all(sorted(r) == list(range(N)) for r in LATIN), "rows not permutations"
    assert all(sorted(LATIN[r][c] for r in range(N)) == list(range(N)) for c in range(N)), \
        "columns not permutations"
    for r in range(N):
        assert [c for c in range(N) if LATIN[r][c] == c] == [r], f"row {r} fixed points"
    for c in range(N):
        assert [r for r in range(N) if LATIN[r][c] == r] == [c], f"col {c} fixed points"
    print(f"[A] Latin square {N}x{N}: rows/cols permutations, exactly one fixed point each  (PASS)")

    all_cells = [(x, y, LATIN[x][y]) for x in range(N) for y in range(N)]
    diag = [c for c in all_cells if c[0] == c[1]]
    valid = [c for c in all_cells if c[0] != c[1]]
    print(f"[A] cells {len(all_cells)}, diagonal {len(diag)} (all violate C1), valid {len(valid)}")
    assert len(valid) == 30

    # 2) 逐人检查（v1 遗漏的那条）
    bad = [c for c in valid if len(set(c)) < 3]
    assert not bad, f"per-person C1 violated by: {bad}"
    print("[A] every valid codeword has 3 DISTINCT coordinates  (per-person C1, PASS)")

    # 3) 逐对性质
    mx = max(agreement(a, b) for a, b in itertools.combinations(valid, 2))
    assert mx == 1, f"pairwise agreement = {mx}"
    print(f"[A] pairwise agreement over the 30 = {mx}  (PASS)")

    # 4) 删任意 1 个 -> 29 个，三坐标计数均为 [5,5,5,5,5,4]
    ok = 0
    for drop in range(len(valid)):
        kept = valid[:drop] + valid[drop + 1:]
        if len(kept) != 29:
            continue
        good = True
        for k in range(3):
            cnt = sorted((sum(1 for c in kept if c[k] == s) for s in range(N)), reverse=True)
            if cnt != [5, 5, 5, 5, 5, 4]:
                good = False
                break
        if good and all(len(set(c)) == 3 for c in kept):
            ok += 1
    print(f"[A] all 30 single-deletions give 29 codewords with counts [5,5,5,5,5,4]: {ok}/30  (PASS)")
    assert ok == 30


# ---------------------------------------------------------------- B
def part_b():
    print()
    size_max = 4 ** (4 - 3 + 1)
    print(f"[B] afternoon: 4 sessions x 4 groups => code length 4, alphabet 4")
    print(f"[B] 'pair meets at most once' <=> d>=3 => Singleton: |C| <= 4^2 = {size_max}")
    print(f"[B] {size_max} < 29 => some pair MUST share an afternoon group twice  (obstruction)")
    assert size_max < 29


# ---------------------------------------------------------------- C
def part_c():
    print()
    print("[C] in-house layer: K9 - 3e decomposition (ILLUSTRATIVE example)")
    V = list(range(N_INH))

    def tri(a, b, c):
        return [tuple(sorted(e)) for e in itertools.combinations([a, b, c], 2)]

    afternoons = [
        tri(0, 1, 2) + [(3, 6), (4, 7), (5, 8)],
        tri(3, 4, 5) + [(0, 6), (1, 7), (2, 8)],
        tri(6, 7, 8) + [(0, 3), (1, 4), (2, 5)],
        tri(0, 4, 8) + [(1, 3), (2, 6), (5, 7)],
    ]
    mornings = [
        [(0, 5), (2, 3), (4, 6)],
        [(1, 5), (0, 7), (2, 4)],
        [(1, 6), (2, 7), (3, 8)],
    ]
    never = [(1, 8), (3, 7), (5, 6)]

    def is_matching(edges):
        vs = [v for e in edges for v in e]
        return len(edges) == 3 and len(set(vs)) == 6

    def shape_ok(edges):
        if len(edges) != 6:
            return False
        deg = {}
        for a, b in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        if sorted(deg.values()) != [1] * 6 + [2] * 3:
            return False
        two = [v for v, d in deg.items() if d == 2]
        return all(tuple(sorted((a, b))) in edges for a, b in itertools.combinations(two, 2))

    for i, blk in enumerate(afternoons):
        assert shape_ok(blk), f"afternoon {i} not K3 u 3K2"
    for i, m in enumerate(mornings):
        assert is_matching(m), f"morning {i} not a matching of size 3"

    used = [tuple(sorted(e)) for blk in afternoons + mornings for e in blk]
    assert len(used) == 33 and len(set(used)) == 33, "edges must be distinct"
    leftover = set(itertools.combinations(V, 2)) - set(used)
    assert leftover == set(tuple(sorted(e)) for e in never), "leftover mismatch"
    assert is_matching(never)
    print("[C] 4 x (K3 u 3K2) + 3 x matching(3) = 33 edges, leftover 3 = a matching  (PASS)")
    print(f"[C] leftover (illustrative): {never}")
    print("[C] NOTE: the production schedule uses the decomposition found by")
    print("         code/stageA_align.py (see results/stageA_align.json); this one")
    print("         only serves as a hand-checkable existence proof.")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
