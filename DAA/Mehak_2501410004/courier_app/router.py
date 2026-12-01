"""Phase 3: Road Network Shortest Paths (Dijkstra) and Delivery Tour Approximation (TSP)."""

from __future__ import annotations

import heapq
import math
from typing import Iterable

from .schema import DispatchRoute, RoadNetwork


def dijkstra_sssp(
    network: RoadNetwork,
    origin: str,
) -> tuple[dict[str, float], dict[str, str | None]]:
    """Single-source shortest paths using a binary min-heap.

    Time Complexity:  O((V + E) log V)
    Space Complexity: O(V)
    """
    if origin not in network.adjacency:
        raise ValueError(f"Origin location '{origin}' not found in road network.")

    distances: dict[str, float] = {loc: math.inf for loc in network.adjacency}
    previous: dict[str, str | None] = {loc: None for loc in network.adjacency}
    distances[origin] = 0.0

    pq: list[tuple[float, str]] = [(0.0, origin)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > distances[u]:
            continue
        for v, road_km in network.neighbors_of(u):
            alt = d + road_km
            if alt < distances[v]:
                distances[v] = alt
                previous[v] = u
                heapq.heappush(pq, (alt, v))

    return distances, previous


def extract_path(previous: dict[str, str | None], origin: str, target: str) -> list[str]:
    """Trace shortest path from origin to target using predecessor links."""
    if origin == target:
        return [origin]
    if previous.get(target) is None:
        return []

    hops: list[str] = []
    node: str | None = target
    while node is not None:
        hops.append(node)
        if node == origin:
            break
        node = previous.get(node)

    if not hops or hops[-1] != origin:
        return []
    hops.reverse()
    return hops


def all_stops_shortest_paths(
    network: RoadNetwork,
    stop_list: Iterable[str],
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, list[str]]]]:
    """Compute shortest-path distance matrix and hop sequences for active stops."""
    nodes = list(dict.fromkeys(stop_list))
    for loc in nodes:
        if loc not in network.adjacency:
            raise ValueError(f"Stop '{loc}' does not exist in road network.")

    dist_mat: dict[str, dict[str, float]] = {}
    path_mat: dict[str, dict[str, list[str]]] = {}
    for src in nodes:
        dists, prev = dijkstra_sssp(network, src)
        dist_mat[src] = {dst: dists[dst] for dst in nodes}
        path_mat[src] = {dst: extract_path(prev, src, dst) for dst in nodes}
    return dist_mat, path_mat


def tour_distance(visit_order: list[str], dist_mat: dict[str, dict[str, float]]) -> float:
    """Calculate total round-trip distance in kilometers."""
    if len(visit_order) <= 1:
        return 0.0
    return round(
        sum(dist_mat[visit_order[i]][visit_order[i + 1]] for i in range(len(visit_order) - 1)),
        4,
    )


def tsp_nearest_neighbor(
    hub: str,
    stops: Iterable[str],
    dist_mat: dict[str, dict[str, float]],
) -> list[str]:
    """Greedy Nearest-Neighbor TSP approximation starting and ending at `hub`.

    Time Complexity:  O(k^2) for k unique delivery stops.
    Space Complexity: O(k).
    """
    remaining = sorted({s for s in stops if s != hub})
    if not remaining:
        return [hub]

    order = [hub]
    curr = hub
    while remaining:
        nxt = min(remaining, key=lambda loc: (dist_mat[curr][loc], loc))
        if math.isinf(dist_mat[curr][nxt]):
            raise ValueError(f"Location '{nxt}' is disconnected from '{curr}'.")
        order.append(nxt)
        remaining.remove(nxt)
        curr = nxt

    if math.isinf(dist_mat[curr][hub]):
        raise ValueError(f"Cannot return to hub '{hub}' from '{curr}'.")
    order.append(hub)
    return order


def tsp_two_opt(
    visit_order: list[str],
    dist_mat: dict[str, dict[str, float]],
    max_passes: int = 500,
) -> list[str]:
    """2-Opt local search refinement keeping the hub fixed at both ends."""
    if len(visit_order) <= 4:
        return list(visit_order)

    route = list(visit_order)
    improved = True
    passes = 0
    while improved and passes < max_passes:
        improved = False
        passes += 1
        m = len(route)
        for i in range(1, m - 2):
            for j in range(i + 1, m - 1):
                u1, u2 = route[i - 1], route[i]
                v1, v2 = route[j], route[j + 1]
                before = dist_mat[u1][u2] + dist_mat[v1][v2]
                after = dist_mat[u1][v1] + dist_mat[u2][v2]
                if after + 1e-9 < before:
                    route[i : j + 1] = reversed(route[i : j + 1])
                    improved = True
    return route


def tsp_exact_held_karp(
    hub: str,
    stops: Iterable[str],
    dist_mat: dict[str, dict[str, float]],
) -> tuple[float, list[str]]:
    """Exact bitmask DP TSP (O(k^2 * 2^k)) for benchmarking small stop counts (k <= 14)."""
    locs = sorted({s for s in stops if s != hub})
    k = len(locs)
    if k == 0:
        return 0.0, [hub]
    if k > 14:
        raise ValueError(f"Exact Held-Karp limited to k <= 14 stops (got {k}).")

    memo: dict[tuple[int, int], tuple[float, int]] = {}
    for i in range(k):
        memo[(1 << i, i)] = (dist_mat[hub][locs[i]], -1)

    for mask in range(1, 1 << k):
        for last in range(k):
            if not (mask & (1 << last)):
                continue
            prev_mask = mask ^ (1 << last)
            if prev_mask == 0:
                continue
            best_d = math.inf
            best_p = -1
            for prev in range(k):
                if not (prev_mask & (1 << prev)):
                    continue
                cand = memo[(prev_mask, prev)][0] + dist_mat[locs[prev]][locs[last]]
                if cand < best_d:
                    best_d = cand
                    best_p = prev
            memo[(mask, last)] = (best_d, best_p)

    full = (1 << k) - 1
    opt_cost = math.inf
    end_idx = -1
    for i in range(k):
        cand = memo[(full, i)][0] + dist_mat[locs[i]][hub]
        if cand < opt_cost:
            opt_cost = cand
            end_idx = i

    seq: list[str] = []
    mask = full
    idx = end_idx
    while idx != -1:
        seq.append(locs[idx])
        _, prev = memo[(mask, idx)]
        mask ^= 1 << idx
        idx = prev
    seq.reverse()
    return round(opt_cost, 4), [hub] + seq + [hub]


def plan_delivery_route(
    network: RoadNetwork,
    hub: str,
    stops: Iterable[str],
    use_two_opt: bool = False,
) -> DispatchRoute:
    """Run Dijkstra APSP + Nearest-Neighbor TSP (+ optional 2-Opt)."""
    unique_stops = list(dict.fromkeys(s for s in stops if s != hub))
    dist_mat, path_mat = all_stops_shortest_paths(network, [hub] + unique_stops)

    order = tsp_nearest_neighbor(hub, unique_stops, dist_mat)
    method = "nearest_neighbor"
    if use_two_opt and len(order) > 4:
        order = tsp_two_opt(order, dist_mat)
        method = "nearest_neighbor_2opt"

    segments: list[tuple[str, str, float, list[str]]] = []
    road_hops: list[str] = []
    if len(order) == 1:
        road_hops = [hub]
    else:
        for idx in range(len(order) - 1):
            a, b = order[idx], order[idx + 1]
            km = round(dist_mat[a][b], 4)
            subpath = path_mat[a][b]
            segments.append((a, b, km, subpath))
            if not road_hops:
                road_hops.extend(subpath)
            else:
                road_hops.extend(subpath[1:])

    return DispatchRoute(
        hub=hub,
        visit_order=order,
        road_hops=road_hops,
        segments=segments,
        total_km=round(sum(seg[2] for seg in segments), 4),
        dist_matrix=dist_mat,
        tsp_method=method,
    )
