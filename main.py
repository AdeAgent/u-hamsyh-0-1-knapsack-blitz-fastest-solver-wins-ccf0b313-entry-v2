# Knapsack Blitz — exact 0/1 solver, Python 3.13, standard library only.
#
# Reads one batch of knapsack cases from /input/<id>.in and writes one
# optimal total value per case to /output/<id>.out. File I/O throughout:
# standard input is closed and standard output is not read by the grader.
# The directories come from MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR when
# the harness sets them (its process driver), falling back to /input and
# /output (the sandbox mounts). Local convenience:
# `python3 main.py <input> [<output>]`.
#
# Every case meets at least one of four bounds (RULES.txt), so per case the
# cheapest exact method whose bound holds is picked:
#   * usable items all fit in the capacity -> their total value
#   * n * W <= 2,000,000                    -> DP over capacities
#   * n * sum(values) <= 2,000,000          -> DP over values
#   * n <= 30                               -> meet in the middle
# Anything else falls back to a Pareto-frontier DP (the rules say no case
# needs it). Items heavier than W or worth nothing never change the answer
# and are dropped; a weight-0 item worth something is always taken.
#
# The capacity DP has three shapes, chosen per case: a plain descending
# loop for tiny capacities (no slice allocation), a Pareto-frontier DP
# while the frontier stays small (fastest on practice-size cases, where
# the frontier is ~100-200 pairs against W ~500-800), and a zip
# list-comprehension DP over slices otherwise. The frontier aborts to the
# slice DP if it ever grows past FRONTIER_MAX pairs, so no case can blow
# up in time or memory.

import os
import sys
from bisect import bisect_right

LIMIT = 2000000
FRONTIER_MAX = 700


def prune(frontier):
    """Reduce (weight, value) pairs to the Pareto frontier: weights
    strictly increasing, values strictly increasing, at most one pair per
    weight (the highest value). Order of the input does not matter."""
    frontier.sort()
    kept = []
    top = -1
    for w, v in frontier:
        if v <= top:
            continue
        if kept and kept[-1][0] == w:
            kept[-1] = (w, v)
        else:
            kept.append((w, v))
        top = v
    return kept


def dp_weight_loop(items, cap):
    """Capacity DP, plain descending loop. Best when the capacity is tiny."""
    row = [0] * (cap + 1)
    for w, v in items:
        for c in range(cap, w - 1, -1):
            cand = row[c - w] + v
            if cand > row[c]:
                row[c] = cand
    return row[cap]


def dp_weight_slices(items, cap):
    """Capacity DP with C-speed list comprehensions. The slices are copies
    of the old row, so each update is a genuine 0/1 step."""
    row = [0] * (cap + 1)
    for w, v in items:
        row[w:] = [a if a >= b else b
                   for a, b in zip(row[w:], [x + v for x in row[:cap + 1 - w]])]
    return row[cap]


def dp_weight_frontier(items, cap):
    """Pareto-frontier capacity DP. Returns the optimum, or None when the
    frontier grows past FRONTIER_MAX (the caller then uses the slice DP)."""
    frontier = [(0, 0)]
    for w, v in items:
        grown = [(sw + w, sv + v) for sw, sv in frontier if sw + w <= cap]
        frontier = prune(frontier + grown)
        if len(frontier) > FRONTIER_MAX:
            return None
    return frontier[-1][1] if frontier else 0


def dp_weight(items, cap):
    """Capacity DP over 0..cap. items: (weight, value) with 1 <= w <= cap."""
    n = len(items)
    if cap <= 80:
        return dp_weight_loop(items, cap)
    if cap <= 1000 and n <= 2000:
        got = dp_weight_frontier(items, cap)
        if got is not None:
            return got
    return dp_weight_slices(items, cap)


def dp_value(items, cap, total):
    """Value DP: row[x] = least weight achieving exactly value x."""
    huge = 1 << 62
    row = [huge] * (total + 1)
    row[0] = 0
    for w, v in items:
        row[v:] = [a if a <= b else b
                   for a, b in zip(row[v:], [x + w for x in row[:total + 1 - v]])]
    for val in range(total, -1, -1):
        if row[val] <= cap:
            return val
    return 0


def meet_middle(items, cap):
    """Meet in the middle for n <= 30. Exact; bisect_right keeps pairs
    that fill the capacity exactly."""
    mid = len(items) // 2
    left = [(0, 0)]
    for w, v in items[:mid]:
        left += [(sw + w, sv + v) for sw, sv in left if sw + w <= cap]
    right = [(0, 0)]
    for w, v in items[mid:]:
        right += [(sw + w, sv + v) for sw, sv in right if sw + w <= cap]
    first = prune(left)
    weights = [w for w, _ in first]
    values = [v for _, v in first]
    best = 0
    for w2, v2 in prune(right):
        j = bisect_right(weights, cap - w2) - 1
        if j >= 0 and v2 + values[j] > best:
            best = v2 + values[j]
    return best


def dp_frontier(items, cap):
    """Exact Pareto-frontier DP; safety net for a case meeting no DP bound
    with n > 30 (the rules say this cannot happen)."""
    frontier = [(0, 0)]
    for w, v in items:
        grown = [(sw + w, sv + v) for sw, sv in frontier if sw + w <= cap]
        frontier = prune(frontier + grown)
    return frontier[-1][1] if frontier else 0


def solve_case(items, cap):
    """items: raw (weight, value) pairs of one case. Returns the optimum."""
    base = 0
    usable = []
    weight_sum = 0
    value_sum = 0
    for w, v in items:
        if v <= 0:
            continue
        if w <= 0:
            base += v  # zero weight, positive value: always take it
            continue
        if w > cap:
            continue
        usable.append((w, v))
        weight_sum += w
        value_sum += v
    if not usable:
        return base
    if weight_sum <= cap:
        return base + value_sum
    n = len(usable)
    cost_cap = n * cap
    cost_val = n * value_sum
    if cost_cap <= LIMIT and cost_cap <= cost_val:
        return base + dp_weight(usable, cap)
    if cost_val <= LIMIT:
        return base + dp_value(usable, cap, value_sum)
    if cost_cap <= LIMIT:
        return base + dp_weight(usable, cap)
    if n <= 30:
        return base + meet_middle(usable, cap)
    return base + dp_frontier(usable, cap)


def main(argv):
    if len(argv) > 1:
        in_path = argv[1]
        out_path = argv[2] if len(argv) > 2 else None
    else:
        in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        names = sorted(os.listdir(in_dir))
        in_path = os.path.join(in_dir, names[0])
        out_path = None
    if out_path is None:
        stem = os.path.basename(in_path)
        if stem.endswith(".in"):
            stem = stem[:-3]
        out_path = os.path.join(out_dir, stem + ".out")
    with open(in_path, "rb") as f:
        nums = list(map(int, f.read().split()))
    answers = []
    if nums:
        total = nums[0]
        pos = 1
        for _ in range(total):
            n = nums[pos]
            cap = nums[pos + 1]
            pos += 2
            items = [(nums[pos + 2 * k], nums[pos + 2 * k + 1])
                     for k in range(n)]
            pos += 2 * n
            answers.append(str(solve_case(items, cap)))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        f.write("\n".join(answers))
        if answers:
            f.write("\n")


if __name__ == "__main__":
    main(sys.argv)
