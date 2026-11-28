#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
graph_view_probe.py — 用图论 / 编码论视角探查本题结构

A. 上午层 = q 元码（长度 3、字母表 6、两两 Hamming 一致位数 <= 1）
   用 6 阶 Latin 方阵构造 TD(3,6) 得 36 个码字，删 7 个，
   使每个坐标的符号计数恰为 {5,5,5,5,5,4}（即每场组容量）。

B. 下午层 = 长度 4、字母表 4 的码。Singleton 界给 4^2 = 16 < 29，
   ⇒ 下午不可能做到「任意两人最多同组 1 次」。第二个硬障碍。

C. 内部董事层 = K9 - 3e 的显式分解：
   4 个「K3 ∪ 3K2」（下午）+ 3 个「大小 3 的匹配」（上午），
   剩余恰 3 条边 = 永远不同组的 3 对。

运行： python code/graph_view_probe.py
依赖： 仅标准库
输出： 纯 ASCII
"""

import itertools

N = 6
N_INHOUSE = 9


# ---------------------------------------------------------------- A
def build_td36(n=N):
    """Latin 方阵 L(x,y) = (x+y) mod n  ->  码字 (x, y, x+y)。"""
    return [(x, y, (x + y) % n) for x in range(n) for y in range(n)]


def agreement(a, b):
    return sum(1 for p, q in zip(a, b) if p == q)


def part_a():
    code = build_td36()
    mx = max(agreement(a, b) for a, b in itertools.combinations(code, 2))
    print(f"[A] TD(3,{N}) codewords = {len(code)}, max pairwise agreement = {mx}")
    assert mx == 1
    print("[A] OK: 上午层可由码构造，任意两人上午最多同组 1 次")

    def find_deletion(r_star, c_star, s_star, n=N):
        rowcap = {r: (2 if r == r_star else 1) for r in range(n)}
        colcap = {c: (2 if c == c_star else 1) for c in range(n)}
        symcap = {s: (2 if s == s_star else 1) for s in range(n)}
        chosen = []

        def bt(r, colcnt, symcnt):
            if r == n:
                if all(colcnt[c] == colcap[c] for c in range(n)) and \
                   all(symcnt[s] == symcap[s] for s in range(n)):
                    return list(chosen)
                return None
            avail = [c for c in range(n) if colcnt[c] < colcap[c]]
            for combo in itertools.combinations(avail, rowcap[r]):
                syms = [(r + c) % n for c in combo]
                if len(set(syms)) != len(syms):
                    continue
                if any(symcnt[s] >= symcap[s] for s in syms):
                    continue
                for c, s in zip(combo, syms):
                    colcnt[c] += 1
                    symcnt[s] += 1
                    chosen.append((r, c, s))
                got = bt(r + 1, colcnt, symcnt)
                if got:
                    return got
                for c, s in zip(combo, syms):
                    colcnt[c] -= 1
                    symcnt[s] -= 1
                    chosen.pop()
            return None

        return bt(0, {c: 0 for c in range(n)}, {s: 0 for s in range(n)})

    found = None
    for r_star, c_star, s_star in itertools.product(range(N), repeat=3):
        got = find_deletion(r_star, c_star, s_star)
        if got:
            found = (r_star, c_star, s_star, got)
            break
    assert found
    r_star, c_star, s_star, del_cells = found
    print(f"[A] doubled row/col/sym = {r_star}/{c_star}/{s_star}; delete {len(del_cells)} codewords")

    deleted = set(del_cells)
    kept = [c for c in build_td36() if c not in deleted]
    assert len(kept) == 29
    for coord in range(3):
        cnt = {}
        for cw in kept:
            cnt[cw[coord]] = cnt.get(cw[coord], 0) + 1
        profile = sorted(cnt.values(), reverse=True)
        assert profile == [5, 5, 5, 5, 5, 4], profile
    print("[A] all three coords have symbol counts [5,5,5,5,5,4]  (PASS)")
    mx2 = max(agreement(a, b) for a, b in itertools.combinations(kept, 2))
    assert mx2 == 1
    print("[A] 29 codewords still pairwise agreement <= 1  (PASS)")
    return kept


# ---------------------------------------------------------------- B
def part_b():
    print()
    print("[B] 下午层：4 场 x 4 组 => 长度 4、字母表 4 的码")
    size_max = 4 ** (4 - 3 + 1)
    print(f"[B] 若要「最多同组 1 次」即 d>=3，Singleton: |C| <= 4^2 = {size_max}")
    print(f"[B] {size_max} < 29  => 下午层必然存在配对同组 >= 2 次")
    assert size_max < 29


# ---------------------------------------------------------------- C
def part_c():
    print()
    print("[C] 内部董事层：K9 - 3e 的显式分解")
    V = list(range(N_INHOUSE))

    tri = lambda a, b, c: [tuple(sorted(e)) for e in itertools.combinations([a, b, c], 2)]

    afternoons = [
        tri(0, 1, 2) + [(3, 6), (4, 7), (5, 8)],   # 三角形 T0 + T1-T2 配对
        tri(3, 4, 5) + [(0, 6), (1, 7), (2, 8)],   # 三角形 T1 + T0-T2 配对
        tri(6, 7, 8) + [(0, 3), (1, 4), (2, 5)],   # 三角形 T2 + T0-T1 配对
        tri(0, 4, 8) + [(1, 3), (2, 6), (5, 7)],   # 横截三角形 + 剩余配对
    ]
    mornings = [
        [(0, 5), (2, 3), (4, 6)],
        [(1, 5), (0, 7), (2, 4)],
        [(1, 6), (2, 7), (3, 8)],
    ]
    never = [(1, 8), (3, 7), (5, 6)]

    def is_matching(edges):
        vs = [v for e in edges for v in e]
        return len(vs) == len(set(vs)) and len(edges) == 3

    def is_k3_plus_3k2(edges):
        if len(edges) != 6:
            return False
        deg = {}
        for a, b in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        if sorted(deg.values()) != [1] * 6 + [2] * 3:
            return False
        # 三角形存在 iff 有一条边同时邻接另外两条独立边
        for a, b in edges:
            na = [e for e in edges if a in e and e != (a, b)]
            nb = [e for e in edges if b in e and e != (a, b)]
            if len(na) == 1 and len(nb) == 1 and set(na[0]) & set(nb[0]):
                return True
        return False

    for i, blk in enumerate(afternoons):
        assert is_k3_plus_3k2(blk), f"afternoon block {i} is not K3 u 3K2"
    for i, blk in enumerate(mornings):
        assert is_matching(blk), f"morning matching {i} is not a matching of size 3"
    print(f"[C] shape check PASS: 4 x (K3 u 3K2) + 3 x matching(3)")

    used = [tuple(sorted(e)) for blk in afternoons + mornings for e in blk]
    assert len(used) == 33, len(used)
    assert len(set(used)) == 33, "edges must be pairwise distinct"
    all_edges = set(itertools.combinations(V, 2))
    leftover = all_edges - set(used)
    print(f"[C] edges used = {len(set(used))}; leftover = {sorted(leftover)}")
    assert leftover == set(tuple(sorted(e)) for e in never), "leftover must be the 3 never-meet pairs"
    assert is_matching(never)
    print("[C] PASS: K9 - 3e is exactly partitioned into 3 matchings(3) + 4 (K3 u 3K2)")
    print("[C] => 3 对内部董事永不同组，且该配置手算即可构造")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
