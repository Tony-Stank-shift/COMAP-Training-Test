#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diagnose_846.py — 诊断当前最好解（846）的局部缺陷

输出：
  1. 所有 M = 3 的配对：类型、在哪几场同组（上午/下午分别几场）
  2. 所有 M = 0 的配对：类型
  3. 每场会议的组结构（谁能自由动、谁固定）
  4. "可动空间"：哪些外部董事在哪些场次的组可以被换

运行： python code/diagnose_846.py
"""

import itertools
import json
import os
import sys
try:                                      # 保证在 GBK 控制台下也不崩
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "results", "refined_best.json")

N_INH = 9


def main():
    with open(PATH, encoding="utf-8") as fh:
        J = json.load(fh)
    m2c = {int(k): v for k, v in J["member_to_codeword"].items()}
    after = [{int(k): v for k, v in day.items()} for day in J["afternoon_schedule"]]
    M = {tuple(int(x) for x in k.split(",")): v for k, v in J["M"].items()}

    def type_of(i, j):
        if j <= N_INH:
            return "IH"
        if i > N_INH:
            return "EE"
        return "cross"

    def morning_sessions(i, j):
        return [s + 1 for s in range(3) if m2c[i][s] == m2c[j][s]]

    def afternoon_sessions(i, j):
        return [s + 1 for s in range(4) if any(i in g and j in g for g in after[s].values())]

    print("=" * 78)
    print("1. M = 3 的配对（9 个）")
    print("=" * 78)
    n3 = [(k, v) for k, v in M.items() if v == 3]
    for (i, j), v in sorted(n3):
        ms = morning_sessions(i, j)
        as_ = afternoon_sessions(i, j)
        print(f"  ({i:>2},{j:>2}) [{type_of(i,j):<5}] M={v}  上午场 {ms}  下午场 {as_}")

    print()
    print("=" * 78)
    print("2. M = 0 的配对")
    print("=" * 78)
    n0 = [(k, v) for k, v in M.items() if v == 0]
    by_type = {"IH": [], "cross": [], "EE": []}
    for (i, j), _ in sorted(n0):
        by_type[type_of(i, j)].append((i, j))
    for t, lst in by_type.items():
        print(f"  {t:<5} {len(lst):>2} 对: {lst}")

    print()
    print("=" * 78)
    print("3. 下午 4 场的组结构")
    print("=" * 78)
    for s, day in enumerate(after):
        print(f"  第 {s+1} 场：")
        for k, members in sorted(day.items()):
            inh = [m for m in members if m <= N_INH]
            ext = [m for m in members if m > N_INH]
            print(f"    组{k} ({len(members)}人)  内部={inh}  外部={ext}")

    print()
    print("=" * 78)
    print("4. 可动空间")
    print("=" * 78)
    print("  内部董事：4 场里全部固定（A1 骨架锁定）")
    print("  外部董事：每场可在 4 个组之间换（只受每组恰好 5 人的限制）")
    print(f"  状态空间：每场 20!/(5!^4 · 4!) = "
          f"{__import__('math').factorial(20)//(__import__('math').factorial(5)**4 * __import__('math').factorial(4)):,}")
    print("  => 单场互换邻域远小于状态空间，局部最优很正常")

    print()
    print("=" * 78)
    print("5. 上界敏感性：若能把 9 个 M=3 全部降到 M<=2 会怎样")
    print("=" * 78)
    dist = {}
    for v in M.values():
        dist[v] = dist.get(v, 0) + 1
    print(f"  当前分布: {dict(sorted(dist.items()))}")
    print(f"  当前 SumM^2 = {sum(v*v for v in M.values())}")
    print(f"  注意：SumM = 532 是常数，所以把某个 M 降 1，必然有另一个 M 升 1。")
    print(f"  降 M=3 -> M=2 会让 SumM^2 少 5，但被抬的那一对会多 2(M_old)+1，")
    print(f"  所以只有「拆掉高值、填高低值」同时发生才赚。")

    # 找出「把 A 降 1、把 B 升 1」最赚的组合
    print()
    print("  最赚的转移（降一对的 M、升一对的 M）：")
    gains = []
    vals = sorted(M.items(), key=lambda kv: kv[1])
    for (ka, va) in vals:
        for (kb, vb) in reversed(vals):
            if va >= vb:
                continue
            # 把 a 降 1、b 升 1
            d = ((va - 1) ** 2 + (vb + 1) ** 2) - (va * va + vb * vb)
            gains.append((d, ka, va, kb, vb))
    gains.sort()
    for d, ka, va, kb, vb in gains[:6]:
        print(f"    {ka}({va}) -> {va-1}  与  {kb}({vb}) -> {vb+1}   净变化 {d:+d}")


if __name__ == "__main__":
    sys.exit(main())
