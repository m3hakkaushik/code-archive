"""Unit and integration tests for Mehak's Mini-Courier Planner (2501410004)."""

from __future__ import annotations

import math
import random
from pathlib import Path

import pytest

from courier_app.engine import run_courier_planner
from courier_app.packer import (
    solve_knapsack_1d,
    solve_knapsack_2d,
    solve_knapsack_bruteforce,
    solve_knapsack_greedy_ratio,
)
from courier_app.prioritizer import (
    bottom_up_merge_sort,
    dispatch_urgency_key,
    median3_quick_sort,
    prioritize_shipments,
    selection_sort,
)
from courier_app.router import (
    all_stops_shortest_paths,
    dijkstra_sssp,
    extract_path,
    tour_distance,
    tsp_exact_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
)
from courier_app.schema import RoadNetwork, Shipment, build_synthetic_network, load_dataset

BASE = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("method", ["bottom_up_merge", "median3_quick", "selection", "timsort"])
def test_prioritizer_sorting_methods(method: str) -> None:
    s1 = Shipment("S1", "A", weight=5, value=50, deadline=3, priority=2)
    s2 = Shipment("S2", "B", weight=2, value=40, deadline=1, priority=1)
    s3 = Shipment("S3", "C", weight=4, value=80, deadline=1, priority=2)
    s4 = Shipment("S4", "D", weight=3, value=30, deadline=5, priority=3)

    assert prioritize_shipments([], method=method) == []
    assert prioritize_shipments([s1], method=method) == [s1]
    assert prioritize_shipments([s1, s2, s3, s4], method=method) == sorted(
        [s1, s2, s3, s4], key=dispatch_urgency_key
    )


def test_bottom_up_merge_sort_is_stable() -> None:
    pairs = [(3, "a"), (1, "x"), (3, "b"), (1, "y"), (3, "c")]
    assert bottom_up_merge_sort(pairs, key=lambda p: p[0]) == [
        (1, "x"),
        (1, "y"),
        (3, "a"),
        (3, "b"),
        (3, "c"),
    ]
    assert [p[0] for p in median3_quick_sort(pairs, key=lambda p: p[0])] == [1, 1, 3, 3, 3]
    assert [p[0] for p in selection_sort(pairs, key=lambda p: p[0])] == [1, 1, 3, 3, 3]


def test_knapsack_dp_beats_greedy_and_matches_bruteforce() -> None:
    _, _, cap, shipments, _ = load_dataset(BASE / "data" / "delhi_campus_small.json")
    loaded, postponed, used_w, dp_val, tbl = solve_knapsack_2d(shipments, cap, retain_table=True)
    _, _, greedy_val = solve_knapsack_greedy_ratio(shipments, cap)
    bf_val = solve_knapsack_bruteforce(shipments, cap)

    assert tbl is not None
    assert dp_val == bf_val
    assert dp_val > greedy_val  # Demonstrates 0/1 Knapsack DP optimality over Greedy V/W
    assert used_w <= cap
    assert len(loaded) + len(postponed) == len(shipments)

    rng = random.Random(2501410004)
    for _ in range(20):
        n = rng.randint(1, 11)
        c = rng.randint(4, 28)
        items = [
            Shipment(f"X{i}", "Z1", weight=rng.randint(1, 10), value=rng.randint(10, 95), deadline=2)
            for i in range(n)
        ]
        _, _, w_2d, v_2d, _ = solve_knapsack_2d(items, c, retain_table=False)
        assert v_2d == solve_knapsack_bruteforce(items, c)
        assert v_2d == solve_knapsack_1d(items, c)
        assert w_2d <= c


def test_dijkstra_and_tsp_invariants() -> None:
    net = RoadNetwork(directed=False)
    net.add_road("Hub", "A", 5.0)
    net.add_road("Hub", "B", 2.0)
    net.add_road("B", "A", 1.5)
    net.add_road("A", "C", 4.0)
    net.add_location("Detached")

    dists, prev = dijkstra_sssp(net, "Hub")
    assert dists["A"] == 3.5
    assert dists["C"] == 7.5
    assert math.isinf(dists["Detached"])
    assert extract_path(prev, "Hub", "C") == ["Hub", "B", "A", "C"]
    assert extract_path(prev, "Hub", "Detached") == []

    _, hub, _, shipments, campus_net = load_dataset(BASE / "data" / "delhi_campus_small.json")
    stops = list({s.destination for s in shipments if s.destination != hub})
    dmat, _ = all_stops_shortest_paths(campus_net, [hub] + stops)
    nn = tsp_nearest_neighbor(hub, stops, dmat)
    opt2 = tsp_two_opt(nn, dmat)
    exact_len, _ = tsp_exact_held_karp(hub, stops, dmat)

    assert nn[0] == hub and nn[-1] == hub
    assert set(nn[1:-1]) == set(stops)
    assert tour_distance(opt2, dmat) <= tour_distance(nn, dmat) + 1e-9
    assert exact_len <= tour_distance(opt2, dmat) + 1e-9


@pytest.mark.parametrize(
    "rel_path",
    [
        "data/delhi_campus_small.json",
        "data/ncr_regional_medium.json",
        "data/metro_stress_large.json",
    ],
)
def test_end_to_end_datasets(rel_path: str) -> None:
    title, hub, cap, shipments, net = load_dataset(BASE / rel_path)
    summary = run_courier_planner(
        shipments=shipments,
        network=net,
        hub=hub,
        capacity=cap,
        scenario_title=title,
        retain_dp_table=(cap <= 50),
    )
    assert summary.load_plan.used_weight <= cap
    assert summary.load_plan.total_value > 0
    assert summary.route.visit_order[0] == hub and summary.route.visit_order[-1] == hub
    assert summary.route.total_km > 0


def test_synthetic_network_generation() -> None:
    title, hub, cap, shipments, net = build_synthetic_network(22, 50, 70, seed=101)
    summary = run_courier_planner(shipments, net, hub, cap, scenario_title=title, retain_dp_table=False)
    assert summary.load_plan.used_weight <= cap
    assert summary.route.total_km > 0
