"""CLI runner and execution trace formatter for Mehak's Mini-Courier Planner."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from .engine import run_courier_planner
from .packer import solve_knapsack_greedy_ratio
from .router import tour_distance, tsp_exact_held_karp, tsp_two_opt
from .schema import DispatchSummary, Shipment, load_dataset


def _format_shipments(items: list[Shipment], heading: str) -> str:
    lines = [f"\n--- {heading} ({len(items)}) ---"]
    if not items:
        lines.append("  (none)")
        return "\n".join(lines)
    hdr = f"{'ID':<6} {'Destination':<16} {'Due':>4} {'Prio':>4} {'Wt(kg)':>7} {'Value':>6} {'V/W':>6} {'Item'}"
    lines.append(hdr)
    lines.append("-" * len(hdr))
    for s in items:
        lines.append(
            f"{s.shipment_id:<6} {s.destination:<16} {s.deadline:>3}h {s.priority:>4} "
            f"{s.weight:>7} {s.value:>6} {s.value / s.weight:>6.2f} {s.item_label}"
        )
    return "\n".join(lines)


def _format_dp_matrix(dp: list[list[int]], items: list[Shipment], max_cols: int = 26) -> str:
    rows = len(dp)
    cols = len(dp[0]) if rows else 0
    if cols > max_cols:
        return f"\n[DP Matrix: {rows}x{cols} — omitted (W > {max_cols - 1}); optimal = {dp[-1][-1]}]"

    lines = ["\n--- Phase 2B: 0/1 Knapsack DP Matrix (rows: items 0..n, cols: capacity 0..W) ---"]
    hdr = f"{'Shipment':<11} | " + " ".join(f"{c:>3}" for c in range(cols))
    lines.append(hdr)
    lines.append("-" * len(hdr))
    for idx, row in enumerate(dp):
        tag = "0 (empty)" if idx == 0 else f"{items[idx - 1].shipment_id}(w={items[idx - 1].weight})"
        lines.append(f"{tag:<11} | " + " ".join(f"{v:>3}" for v in row))
    return "\n".join(lines)


def render_dispatch_trace(
    summary: DispatchSummary,
    show_dp: bool = False,
    compare_greedy: bool = False,
    compare_tsp: bool = False,
) -> str:
    out: list[str] = []
    out.append("=" * 80)
    out.append("MINI-COURIER PLANNER — EXECUTION TRACE (Mehak | Roll No: 2501410004)")
    out.append(
        f"Scenario: {summary.scenario_title} | Hub: {summary.hub} | Capacity: {summary.capacity} kg"
    )
    out.append(
        f"Sorting: {summary.load_plan.sort_method} | Routing: {summary.route.tsp_method}"
    )
    out.append("=" * 80)

    out.append(_format_shipments(summary.load_plan.prioritized, "Phase 2A: Prioritized Shipments (Deadline & Urgency)"))

    if show_dp and summary.load_plan.dp_matrix is not None:
        out.append(_format_dp_matrix(summary.load_plan.dp_matrix, summary.load_plan.prioritized))

    out.append(_format_shipments(summary.load_plan.loaded, "Phase 2B: Loaded Shipments (Optimal 0/1 Knapsack DP)"))
    out.append(_format_shipments(summary.load_plan.postponed, "Postponed Shipments (Next Dispatch)"))
    out.append(
        f"\nLoad Summary: {summary.load_plan.used_weight}/{summary.capacity} kg "
        f"({summary.load_plan.fill_percent:.2f}% utilized) | Total Value = {summary.load_plan.total_value}"
    )

    if compare_greedy:
        g_picked, g_w, g_v = solve_knapsack_greedy_ratio(summary.load_plan.prioritized, summary.capacity)
        out.append(
            f"Greedy V/W Baseline : {len(g_picked)} items, {g_w}/{summary.capacity} kg, Value = {g_v} "
            f"(DP gain = +{summary.load_plan.total_value - g_v})"
        )

    out.append("\n--- Phase 3A: Dijkstra Shortest-Path Distance Matrix (km) ---")
    nodes = list(summary.route.dist_matrix.keys())
    if len(nodes) <= 12:
        cw = max(8, max((len(n) for n in nodes), default=8) + 1)
        out.append(f"{'From \\ To':<{cw}} " + " ".join(f"{n:>{cw}}" for n in nodes))
        out.append("-" * ((cw + 1) * (len(nodes) + 1)))
        for u in nodes:
            vals = [
                f"{'INF':>{cw}}" if math.isinf(summary.route.dist_matrix[u][v]) else f"{summary.route.dist_matrix[u][v]:>{cw}.2f}"
                for v in nodes
            ]
            out.append(f"{u:<{cw}} " + " ".join(vals))
    else:
        out.append(f"  [{len(nodes)}x{len(nodes)} shortest-path matrix computed via {len(nodes)} Dijkstra runs]")

    out.append("\n--- Phase 3B: Delivery Route Sequence ---")
    out.append(f"Stop Order    : {' -> '.join(summary.route.visit_order)}")
    out.append(f"Road Traversal: {' -> '.join(summary.route.road_hops)}")
    out.append("\nSegment Breakdown:")
    for idx, (u, v, km, hops) in enumerate(summary.route.segments, start=1):
        out.append(f"  Leg {idx:02d}: {u} -> {v} | {km:.2f} km | Path: {' -> '.join(hops)}")
    out.append(f"\nTotal Route Distance: {summary.route.total_km:.2f} km")

    if compare_tsp and len(summary.route.visit_order) > 4:
        nn_km = summary.route.total_km
        opt2_order = tsp_two_opt(summary.route.visit_order, summary.route.dist_matrix)
        opt2_km = tour_distance(opt2_order, summary.route.dist_matrix)
        out.append("\n--- Phase 4: Route Quality Comparison ---")
        out.append(f"Nearest-Neighbor TSP : {nn_km:.2f} km")
        out.append(f"NN + 2-Opt Refined   : {opt2_km:.2f} km ({' -> '.join(opt2_order)})")
        stops_only = [s for s in dict.fromkeys(summary.route.visit_order) if s != summary.hub]
        if len(stops_only) <= 12:
            exact_km, exact_order = tsp_exact_held_karp(summary.hub, stops_only, summary.route.dist_matrix)
            ratio = nn_km / exact_km if exact_km > 0 else 1.0
            out.append(
                f"Held-Karp Exact TSP  : {exact_km:.2f} km ({' -> '.join(exact_order)}) "
                f"[NN/Exact = {ratio:.3f}x]"
            )

    out.append("\n--- Phase 4: Stage Execution Timings ---")
    out.append(f"  Sorting ({summary.load_plan.sort_method:<15}): {summary.stage_timings_ms['sorting_ms']:8.4f} ms")
    out.append(f"  0/1 Knapsack DP          : {summary.stage_timings_ms['knapsack_dp_ms']:8.4f} ms")
    out.append(f"  Dijkstra + TSP           : {summary.stage_timings_ms['dijkstra_tsp_ms']:8.4f} ms")
    out.append(f"  Total End-to-End         : {summary.stage_timings_ms['total_ms']:8.4f} ms")
    out.append("=" * 80)
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini-Courier Planner (Mehak - 2501410004)")
    parser.add_argument("--dataset", type=str, default="data/delhi_campus_small.json")
    parser.add_argument("--capacity", type=int, default=None)
    parser.add_argument(
        "--sort",
        type=str,
        default="bottom_up_merge",
        choices=["bottom_up_merge", "median3_quick", "selection", "timsort"],
    )
    parser.add_argument("--show-dp", action="store_true")
    parser.add_argument("--compare-greedy", action="store_true")
    parser.add_argument("--compare-tsp", action="store_true")
    parser.add_argument("--two-opt", action="store_true")
    parser.add_argument("--save-trace", type=str, default=None)
    args = parser.parse_args(argv)

    title, hub, default_cap, shipments, network = load_dataset(args.dataset)
    cap = args.capacity if args.capacity is not None else default_cap
    summary = run_courier_planner(
        shipments=shipments,
        network=network,
        hub=hub,
        capacity=cap,
        scenario_title=title,
        sort_method=args.sort,
        retain_dp_table=args.show_dp,
        use_two_opt=args.two_opt,
    )
    text = render_dispatch_trace(
        summary,
        show_dp=args.show_dp,
        compare_greedy=args.compare_greedy,
        compare_tsp=args.compare_tsp,
    )
    print(text)
    if args.save_trace:
        out_p = Path(args.save_trace)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
