"""Phase 2B: Optimal Courier Packing via 0/1 Knapsack Dynamic Programming.

Includes:
- 2D bottom-up DP with explicit keep/skip backtracking
- 1D rolling-array space-optimized DP (O(W) space)
- Greedy Value/Weight heuristic (to contrast why 0/1 Knapsack needs DP)
- Brute-force exact checker for unit tests
"""

from __future__ import annotations

from .schema import Shipment


def solve_knapsack_2d(
    shipments: list[Shipment],
    capacity: int,
    retain_table: bool = True,
) -> tuple[list[Shipment], list[Shipment], int, int, list[list[int]] | None]:
    """Solve 0/1 Knapsack with a full (n+1) x (W+1) DP matrix.

    Time Complexity:  O(n * W)
    Space Complexity: O(n * W)
    """
    if capacity < 0:
        raise ValueError(f"Capacity must be non-negative, got {capacity}")

    n = len(shipments)
    if n == 0 or capacity == 0:
        tbl = [[0] * (capacity + 1) for _ in range(n + 1)] if retain_table else None
        return [], list(shipments), 0, 0, tbl

    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        s = shipments[i - 1]
        wt, val = s.weight, s.value
        above = dp[i - 1]
        row = dp[i]
        for cap in range(capacity + 1):
            if wt <= cap:
                take = val + above[cap - wt]
                skip = above[cap]
                row[cap] = take if take > skip else skip
            else:
                row[cap] = above[cap]

    # Backtrack selected indices
    chosen: set[int] = set()
    rem = capacity
    for i in range(n, 0, -1):
        if dp[i][rem] != dp[i - 1][rem]:
            chosen.add(i - 1)
            rem -= shipments[i - 1].weight

    loaded = [s for idx, s in enumerate(shipments) if idx in chosen]
    postponed = [s for idx, s in enumerate(shipments) if idx not in chosen]
    total_w = sum(s.weight for s in loaded)
    total_v = dp[n][capacity]
    return loaded, postponed, total_w, total_v, (dp if retain_table else None)


def solve_knapsack_1d(shipments: list[Shipment], capacity: int) -> int:
    """Space-optimized O(W) 0/1 Knapsack returning maximum achievable value."""
    if capacity <= 0 or not shipments:
        return 0
    dp = [0] * (capacity + 1)
    for s in shipments:
        if s.weight > capacity:
            continue
        for cap in range(capacity, s.weight - 1, -1):
            cand = dp[cap - s.weight] + s.value
            if cand > dp[cap]:
                dp[cap] = cand
    return dp[capacity]


def solve_knapsack_greedy_ratio(
    shipments: list[Shipment],
    capacity: int,
) -> tuple[list[Shipment], int, int]:
    """Greedy value-to-weight ratio baseline (suboptimal for 0/1 Knapsack).

    Included in Phase 2/4 analysis to demonstrate why DP outperforms greedy
    when indivisible parcels leave unused capacity gaps.
    """
    ordered = sorted(shipments, key=lambda s: (-(s.value / s.weight), -s.value, s.weight))
    picked: list[Shipment] = []
    used = 0
    val = 0
    for s in ordered:
        if used + s.weight <= capacity:
            picked.append(s)
            used += s.weight
            val += s.value
    return picked, used, val


def solve_knapsack_bruteforce(shipments: list[Shipment], capacity: int) -> int:
    """Exact O(2^n) reference solver for testing small inputs."""
    n = len(shipments)

    def dfs(idx: int, rem: int) -> int:
        if idx == n or rem == 0:
            return 0
        best = dfs(idx + 1, rem)
        s = shipments[idx]
        if s.weight <= rem:
            best = max(best, s.value + dfs(idx + 1, rem - s.weight))
        return best

    return dfs(0, capacity)
