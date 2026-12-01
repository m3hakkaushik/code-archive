"""End-to-end execution engine combining sorting, 0/1 Knapsack DP, Dijkstra, and TSP."""

from __future__ import annotations

import time

from .packer import solve_knapsack_2d
from .prioritizer import prioritize_shipments
from .router import plan_delivery_route
from .schema import DispatchSummary, LoadPlan, RoadNetwork, Shipment


def run_courier_planner(
    shipments: list[Shipment],
    network: RoadNetwork,
    hub: str,
    capacity: int,
    scenario_title: str = "Scenario",
    sort_method: str = "bottom_up_merge",
    retain_dp_table: bool = True,
    use_two_opt: bool = False,
) -> DispatchSummary:
    """Execute Phases 2 and 3 in sequence and capture stage timings."""
    t_all = time.perf_counter()

    t0 = time.perf_counter()
    prioritized = prioritize_shipments(shipments, method=sort_method)
    sort_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    loaded, postponed, used_w, total_v, dp_tbl = solve_knapsack_2d(
        prioritized, capacity=capacity, retain_table=retain_dp_table
    )
    knapsack_ms = (time.perf_counter() - t0) * 1000.0

    fill_pct = round((used_w / capacity) * 100.0, 2) if capacity > 0 else 0.0
    load_plan = LoadPlan(
        prioritized=prioritized,
        loaded=loaded,
        postponed=postponed,
        capacity=capacity,
        used_weight=used_w,
        total_value=total_v,
        fill_percent=fill_pct,
        dp_matrix=dp_tbl,
        sort_method=sort_method,
    )

    t0 = time.perf_counter()
    route = plan_delivery_route(
        network=network,
        hub=hub,
        stops=[s.destination for s in loaded],
        use_two_opt=use_two_opt,
    )
    routing_ms = (time.perf_counter() - t0) * 1000.0
    total_ms = (time.perf_counter() - t_all) * 1000.0

    return DispatchSummary(
        scenario_title=scenario_title,
        hub=hub,
        capacity=capacity,
        load_plan=load_plan,
        route=route,
        stage_timings_ms={
            "sorting_ms": round(sort_ms, 4),
            "knapsack_dp_ms": round(knapsack_ms, 4),
            "dijkstra_tsp_ms": round(routing_ms, 4),
            "total_ms": round(total_ms, 4),
        },
    )
