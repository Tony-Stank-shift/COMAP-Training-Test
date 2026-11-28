#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stageB_repair.py — 阶段 B：1 小时通知下的改派算法

题目要求：
  "an algorithm that the secretary could use to adjust the assignments with an
   hour's notice would be appreciated."
两类场景：
  (1) 取消：名单上的人临时不来
  (2) 到访：没被安排的人临时出现

核心观察（决定了算法复杂度）：
  取消一个人后，每场的人数从 29 变 28，规范容量画像变成
      上午 6 组：5,5,5,5,4,4        （原 5,5,5,5,5,4）
      下午 4 组：7,7,7,7            （原 8,7,7,7）
  如果被取消的人恰好在"大组"里，容量画像自动变成规范的，**零移动**；
  否则每场最多需要 **1 次移动**就能恢复规范画像。
  => 改派是 O(场数) 次移动的问题，不是重新求解。

算法：冻结-修复
  1. 移除/加入成员
  2. 逐场把容量调回规范画像（每次移动选 ΔΣM² 最小、且不破坏判据 1 的候选人）
  3. 校验判据 1 / 判据 2，输出移动清单与质量损失

运行： python code/stageB_repair.py [场景数]
输出： results/stageB_repair.json
"""

import itertools
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = os.path.join(ROOT, "results", "refined_best.json")
OUT_PATH = os.path.join(ROOT, "results", "stageB_repair.json")

N_INH = 9
N_MEMBERS = 29


def canonical_sizes(n_members, n_groups):
    """把 n_members 尽量均分到 n_groups 组，返回降序列表。"""
    base, rem = divmod(n_members, n_groups)
    return [base + 1] * rem + [base] * (n_groups - rem)


def load_schedule():
    with open(IN_PATH, encoding="utf-8") as fh:
        J = json.load(fh)
    m2c = {int(k): v for k, v in J["member_to_codeword"].items()}
    state = []
    # 上午 3 场：组号 = 码字坐标（0..5），即高管索引
    for s in range(3):
        groups = [[] for _ in range(6)]
        for m, cw in sorted(m2c.items()):
            groups[cw[s]].append(m)
        state.append([sorted(g) for g in groups])
    # 下午 4 场
    for s in range(4):
        day = J["afternoon_schedule"][s]
        state.append([sorted(day[str(k)]) for k in range(1, 5)])
    return state, J


def co_membership(state):
    M = {}
    for groups in state:
        for g in groups:
            for a, b in itertools.combinations(sorted(g), 2):
                M[(a, b)] = M.get((a, b), 0) + 1
    return M


def total_sq(M):
    return sum(v * v for v in M.values())


def delta_move(M, s_groups, member, from_g, to_g):
    """把 member 从 from_g 组移到 to_g 组，返回 ΔΣM²。"""
    d = 0
    src = [x for x in s_groups[from_g] if x != member]
    dst = list(s_groups[to_g])
    for x in src:
        k = (member, x) if member < x else (x, member)
        m = M.get(k, 0)
        d += (m - 1) ** 2 - m * m
    for x in dst:
        k = (member, x) if member < x else (x, member)
        m = M.get(k, 0)
        d += (m + 1) ** 2 - m * m
    return d


def apply_move(M, s_groups, member, from_g, to_g):
    src = [x for x in s_groups[from_g] if x != member]
    dst = list(s_groups[to_g])
    for x in src:
        k = (member, x) if member < x else (x, member)
        M[k] = M.get(k, 0) - 1
    for x in dst:
        k = (member, x) if member < x else (x, member)
        M[k] = M.get(k, 0) + 1
    s_groups[from_g].remove(member)
    s_groups[to_g].append(member)
    s_groups[to_g].sort()


def c1_ok_after(state, s, member, target_g):
    """成员在本场换到 target_g 后，三个上午场的组号是否仍互异。"""
    if s >= 3:
        return True
    for ss in range(3):
        if ss == s:
            continue
        for gi, g in enumerate(state[ss]):
            if member in g:
                if gi == target_g:
                    return False
                break
    return True


def swap_delta(M, groups, m1, g1, m2, g2):
    """m1: g1->g2, m2: g2->g1，返回 ΔΣM²。"""
    d = 0
    src1 = [x for x in groups[g1] if x != m1]
    src2 = [x for x in groups[g2] if x != m2]
    for x in src1:
        k = (m1, x) if m1 < x else (x, m1)
        v = M.get(k, 0)
        d += (v - 1) ** 2 - v * v
        k = (m2, x) if m2 < x else (x, m2)
        v = M.get(k, 0)
        d += (v + 1) ** 2 - v * v
    for x in src2:
        k = (m1, x) if m1 < x else (x, m1)
        v = M.get(k, 0)
        d += (v + 1) ** 2 - v * v
        k = (m2, x) if m2 < x else (x, m2)
        v = M.get(k, 0)
        d += (v - 1) ** 2 - v * v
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


def fix_criterion2(st, M, moves, verbose=False):
    """在容量已规范的前提下修判据 2：内部↔外部交换，直到无违规或动不了。

    返回仍然违规的组数（会话内求和）。
    """
    for s, groups in enumerate(st):
        guard = 0
        while c2_violations(groups) > 0 and guard < 20:
            guard += 1
            v0 = c2_violations(groups)
            best = None
            for g1, g2 in itertools.combinations(range(len(groups)), 2):
                for m1 in list(groups[g1]):
                    for m2 in list(groups[g2]):
                        if m1 not in groups[g1] or m2 not in groups[g2]:
                            continue
                        # 只有一内一外的交换会改变各组内部董事数
                        if (m1 <= N_INH) == (m2 <= N_INH):
                            continue
                        if s < 3:
                            if not c1_ok_after(st, s, m1, g2):
                                continue
                            if not c1_ok_after(st, s, m2, g1):
                                continue
                        trial = [list(g) for g in groups]
                        trial[g1].remove(m1)
                        trial[g1].append(m2)
                        trial[g2].remove(m2)
                        trial[g2].append(m1)
                        v = c2_violations(trial)
                        if v >= v0:
                            continue
                        d = swap_delta(M, groups, m1, g1, m2, g2)
                        score = (v, d, m1, g1, m2, g2)
                        if best is None or score < best:
                            best = score
            if best is None:
                break
            v, d, m1, g1, m2, g2 = best
            apply_swap(M, groups, m1, g1, m2, g2)
            moves.append(dict(session=s + 1, member=m1, from_group=g1 + 1,
                              to_group=g2 + 1, swap_with=m2, delta_sum_sq=d,
                              purpose="criterion2"))
    return sum(c2_violations(g) for g in st)


def officer_ok(state, n_sessions_morning=3):
    """判据 1：每人三个上午场的组号互不相同。"""
    for m in sorted({x for g in state[0] for x in g}):
        seen = []
        for s in range(n_sessions_morning):
            for gi, g in enumerate(state[s]):
                if m in g:
                    seen.append(gi)
                    break
        if len(set(seen)) != 3:
            return False, m
    return True, None


def inhouse_deviation(state):
    """判据 2 的度量：每组内部董事数与理想值 n_in*size/N 的总绝对偏差。

    注意 n_in 必须从当前状态数出来——取消一位内部董事后 n_in 会从 9 变 8。
    """
    tot = 0.0
    for groups in state:
        n = sum(len(g) for g in groups)
        n_in = sum(1 for g in groups for x in g if x <= N_INH)
        for g in groups:
            ideal = n_in * len(g) / n if n else 0.0
            actual = sum(1 for x in g if x <= N_INH)
            tot += abs(actual - ideal)
    return tot


def c2_violations(groups):
    """判据 2（2-A 档）：|i_g − r_g| ≤ 1 被违反的组数。"""
    n = sum(len(g) for g in groups)
    n_in = sum(1 for g in groups for x in g if x <= N_INH)
    v = 0
    for g in groups:
        r = n_in * len(g) / n if n else 0.0
        a = sum(1 for x in g if x <= N_INH)
        if abs(a - r) > 1 + 1e-9:
            v += 1
    return v


def repair(state, remove=None, add=None, verbose=False):
    """返回 (new_state, moves, metrics)。state 会被复制。"""
    import copy
    st = copy.deepcopy(state)

    # --- 1. 移除 / 加入
    if remove is not None:
        for groups in st:
            for g in groups:
                if remove in g:
                    g.remove(remove)
                    break
    n_members = sum(len(g) for g in st[0]) + (1 if add is not None else 0)

    # --- 2. 加入：逐场挑「与已有同伴重复最少、且满足判据 1」的组
    if add is not None:
        M0 = co_membership(st)
        used_officer = []
        for s in range(len(st)):
            groups = st[s]
            best = None
            for gi in range(len(groups)):
                if s < 3 and gi in used_officer:
                    continue
                d = 0
                for x in groups[gi]:
                    k = (add, x) if add < x else (x, add)
                    c = M0.get(k, 0)
                    d += (c + 1) ** 2 - c * c
                score = (d, len(groups[gi]), gi)
                if best is None or score < best[0]:
                    best = (score, gi)
            gi = best[1]
            groups[gi].append(add)
            groups[gi].sort()
            for x in groups[gi]:
                if x != add:
                    k = (add, x) if add < x else (x, add)
                    M0[k] = M0.get(k, 0) + 1
            if s < 3:
                used_officer.append(gi)

    M = co_membership(st)
    q0 = total_sq(M)
    moves = []

    # --- 2. 逐场把容量调回规范画像
    for s, groups in enumerate(st):
        target = sorted(canonical_sizes(n_members, len(groups)), reverse=True)
        cur = sorted((len(g) for g in groups), reverse=True)
        if cur == target:
            continue
        # 反复：从"超容量"组搬一个人到"欠容量"组
        guard = 0
        while sorted((len(g) for g in groups), reverse=True) != target and guard < 50:
            guard += 1
            sizes = [len(g) for g in groups]
            assert sum(sizes) == sum(target)
            # 找出「超过自己名次配额」的组
            order = sorted(range(len(groups)), key=lambda i: -sizes[i])
            over = None
            for k, gi in enumerate(order):
                if sizes[gi] > target[k]:
                    over = gi
                    break
            if over is None:
                break
            # 搬到当前最小的组
            under = min((gi for gi in range(len(groups)) if gi != over),
                        key=lambda i: (sizes[i], i))

            best = None
            for member in list(groups[over]):
                # 判据 1：该成员在本场的新组号不能与其上午其它场重复
                if s < 3:
                    others = []
                    for ss in range(3):
                        if ss == s:
                            continue
                        for gi in range(len(st[ss])):
                            if member in st[ss][gi]:
                                others.append(gi)
                                break
                    if under in others:
                        continue
                # 判据 2：优先选不增加 2-A 违规数的移动
                trial = [list(g) for g in groups]
                trial[over].remove(member)
                trial[under].append(member)
                v = c2_violations(trial)
                d = delta_move(M, groups, member, over, under)
                score = (v, d, member)
                if best is None or score < best:
                    best = score
            if best is None:
                if verbose:
                    print(f"    session {s+1}: no C1-feasible move, leaving as is")
                break
            _, d, member = best
            apply_move(M, groups, member, over, under)
            moves.append(dict(session=s + 1, member=member, from_group=over + 1,
                              to_group=under + 1, delta_sum_sq=d))

    # --- 3. 容量已规范后，再修判据 2（内部↔外部交换）
    residual_c2 = fix_criterion2(st, M, moves, verbose=verbose)

    q1 = total_sq(M)
    ok, bad = officer_ok(st)
    n_cap = sum(1 for x in moves if x.get("purpose") != "criterion2")
    n_c2 = len(moves) - n_cap
    metrics = dict(
        n_members=n_members,
        sum_sq_before=q0, sum_sq_after=q1, delta=q1 - q0,
        n_moves=len(moves), n_capacity_moves=n_cap, n_c2_moves=n_c2,
        officer_c1_ok=ok, officer_violator=bad,
        inhouse_deviation=round(inhouse_deviation(st), 3),
        c2_violations=residual_c2,
    )
    return st, moves, metrics


def assert_canonical(state, n_members):
    """硬校验：容量画像必须是规范画像，且判据 1 成立。"""
    for s, groups in enumerate(state):
        sizes = sorted((len(g) for g in groups), reverse=True)
        want = canonical_sizes(n_members, len(groups))
        assert sizes == want, f"session {s+1}: sizes {sizes} != canonical {want}"
    ok, bad = officer_ok(state)
    assert ok, f"C1 violated by member {bad}"
    # 每人每场恰好一次
    for s, groups in enumerate(state):
        flat = [x for g in groups for x in g]
        assert len(flat) == len(set(flat)) == n_members, f"session {s+1} not a partition"
    return True


def main():
    n_scen = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    state, J = load_schedule()
    base_q = total_sq(co_membership(state))
    print(f"[B] base schedule: Sum(M^2) = {base_q}, {N_MEMBERS} members")
    ok, bad = officer_ok(state)
    print(f"[B] base C1 (officer) = {ok}  deviation = {inhouse_deviation(state):.3f}")

    # 容量画像
    print("[B] base sizes: morning", [len(g) for g in state[0]],
          " afternoon", [len(g) for g in state[3]])
    print()

    rnd = random.Random(20261128)
    rows = []
    times = []

    def raw_metrics(st):
        MM = co_membership(st)
        return dict(dev=round(inhouse_deviation(st), 3),
                    c2=sum(c2_violations(g) for g in st),
                    sum_sq=total_sq(MM))

    # 场景 A：取消
    for m in range(1, N_MEMBERS + 1):
        t0 = time.perf_counter()
        st, moves, met = repair(state, remove=m)
        dt = time.perf_counter() - t0
        times.append(dt)
        assert_canonical(st, met["n_members"])
        # 对照：只移除、不修复时的判据 2 状态
        import copy as _c
        raw = _c.deepcopy(state)
        for groups in raw:
            for g in groups:
                if m in g:
                    g.remove(m)
                    break
        before = raw_metrics(raw)
        rows.append(dict(kind="cancel", member=m, metrics=met, moves=moves,
                         seconds=dt, before=before))

    # 场景 B：取消后又回来（先移除再放回，29 人）
    for m in range(1, N_MEMBERS + 1):
        import copy
        st0 = copy.deepcopy(state)
        for groups in st0:
            for g in groups:
                if m in g:
                    g.remove(m)
                    break
        before = raw_metrics(st0)
        t0 = time.perf_counter()
        st, moves, met = repair(st0, add=m)
        dt = time.perf_counter() - t0
        times.append(dt)
        assert_canonical(st, met["n_members"])
        rows.append(dict(kind="return", member=m, metrics=met, moves=moves,
                         seconds=dt, before=before))

    # 场景 C：真正的名单外成员到场（第 30 人，外部董事）
    for y in (30,):
        before = raw_metrics(state)
        t0 = time.perf_counter()
        st, moves, met = repair(state, add=y)
        dt = time.perf_counter() - t0
        times.append(dt)
        assert_canonical(st, met["n_members"])
        assert met["n_members"] == 30
        rows.append(dict(kind="arrival", member=y, metrics=met, moves=moves,
                         seconds=dt, before=before))

    # 汇总
    import statistics
    def agg(kind):
        r = [x for x in rows if x["kind"] == kind]
        return r
    print()
    for kind in ("cancel", "return", "arrival"):
        r = agg(kind)
        if not r:
            continue
        mv = [x["metrics"]["n_moves"] for x in r]
        cap = [x["metrics"].get("n_capacity_moves", x["metrics"]["n_moves"]) for x in r]
        c2m = [x["metrics"].get("n_c2_moves", 0) for x in r]
        c2 = [x["metrics"].get("c2_violations", 0) for x in r]
        dev_b = [x["before"]["dev"] for x in r]
        dev_a = [x["metrics"]["inhouse_deviation"] for x in r]
        c2_b = [x["before"]["c2"] for x in r]
        print(f"[B] {kind}: n={len(r)}")
        print(f"    moves total  : min={min(mv)} median={statistics.median(mv)} "
              f"max={max(mv)} mean={statistics.mean(mv):.2f}")
        print(f"    .. capacity  : min={min(cap)} median={statistics.median(cap)} max={max(cap)}")
        print(f"    .. criterion2: min={min(c2m)} median={statistics.median(c2m)} max={max(c2m)}")
        print(f"    deviation    : before med={statistics.median(dev_b):.3f} "
              f"-> after med={statistics.median(dev_a):.3f}")
        print(f"    C2 violations: before total={sum(c2_b)} -> after total={sum(c2)}"
              f"  (still violating: {sum(1 for x in c2 if x > 0)}/{len(r)})")
    c1 = [x["metrics"]["officer_c1_ok"] for x in rows]
    print()
    print(f"[B] scenarios = {len(rows)}   (all passed assert_canonical: capacity + C1)")
    print(f"[B] C1 satisfied in {sum(1 for x in c1 if x)}/{len(c1)} scenarios")
    print(f"[B] runtime: median={statistics.median(times)*1000:.2f} ms "
          f"max={max(times)*1000:.2f} ms")

    payload = dict(base_sum_sq=base_q, scenarios=rows,
                   summary=dict(n=len(rows),
                                moves_mean=statistics.mean(x["metrics"]["n_moves"] for x in rows),
                                moves_max=max(x["metrics"]["n_moves"] for x in rows),
                                runtime_median_s=statistics.median(times),
                                runtime_max_s=max(times),
                                c1_all_ok=all(c1)))
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"[B] written to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
