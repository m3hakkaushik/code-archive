"""Phase 4 Benchmark & Chart Suite for Mehak's Mini-Courier Planner (2501410004)."""

from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from courier_app.engine import run_courier_planner
from courier_app.packer import solve_knapsack_1d, solve_knapsack_2d, solve_knapsack_greedy_ratio
from courier_app.prioritizer import prioritize_shipments
from courier_app.router import (
    all_stops_shortest_paths,
    tour_distance,
    tsp_exact_held_karp,
    tsp_nearest_neighbor,
    tsp_two_opt,
)
from courier_app.schema import build_synthetic_network, load_dataset

OUT_DIR = BASE / "outputs"
CHARTS_DIR = OUT_DIR / "charts"


def _mean_ms(fn, reps: int = 3) -> float:
    samples: list[float] = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return round(sum(samples) / len(samples), 4)


def run_sorting_experiment() -> list[dict]:
    sizes = [50, 120, 300, 600, 1200, 2400, 3600]
    methods = ["selection", "median3_quick", "bottom_up_merge", "timsort"]
    rows: list[dict] = []
    for n in sizes:
        _, _, _, shipments, _ = build_synthetic_network(20, n, 120, seed=500 + n)
        rec: dict = {"n": n}
        for m in methods:
            rec[f"{m}_ms"] = _mean_ms(lambda mm=m, s=shipments: prioritize_shipments(s, method=mm), reps=3)
        rows.append(rec)
    return rows


def run_knapsack_experiment() -> dict:
    vary_n: list[dict] = []
    for n in [30, 60, 120, 240, 420]:
        _, _, _, shipments, _ = build_synthetic_network(15, n, 180, seed=600 + n)
        t2d = _mean_ms(lambda s=shipments: solve_knapsack_2d(s, 180, retain_table=False), reps=3)
        t1d = _mean_ms(lambda s=shipments: solve_knapsack_1d(s, 180), reps=3)
        _, _, dp_val_holder, _, _ = (0, 0, 0, 0, None)
        _, _, _, dp_v, _ = solve_knapsack_2d(shipments, 180, retain_table=False)
        _, _, gr_v = solve_knapsack_greedy_ratio(shipments, 180)
        vary_n.append({"n": n, "capacity": 180, "dp_2d_ms": t2d, "dp_1d_ms": t1d, "dp_val": dp_v, "greedy_val": gr_v})

    vary_w: list[dict] = []
    _, _, _, fixed_s, _ = build_synthetic_network(15, 110, 200, seed=707)
    for cap in [50, 120, 250, 500, 900]:
        t2d = _mean_ms(lambda c=cap: solve_knapsack_2d(fixed_s, c, retain_table=False), reps=3)
        t1d = _mean_ms(lambda c=cap: solve_knapsack_1d(fixed_s, c), reps=3)
        vary_w.append({"n": 110, "capacity": cap, "dp_2d_ms": t2d, "dp_1d_ms": t1d})

    return {"vary_n": vary_n, "vary_w": vary_w}


def run_routing_experiment() -> dict:
    graph_scaling: list[dict] = []
    for v_cnt in [12, 30, 60, 120, 240, 360]:
        _, hub, _, shipments, net = build_synthetic_network(
            v_cnt, max(25, v_cnt), 130, density=0.17, seed=800 + v_cnt
        )
        stops = list(dict.fromkeys(s.destination for s in shipments))[: min(16, v_cnt - 1)]
        req = [hub] + stops
        t_dijk = _mean_ms(lambda: all_stops_shortest_paths(net, req), reps=3)
        dmat, _ = all_stops_shortest_paths(net, req)
        t_nn = _mean_ms(lambda: tsp_nearest_neighbor(hub, stops, dmat), reps=5)
        nn_ord = tsp_nearest_neighbor(hub, stops, dmat)
        t_2opt = _mean_ms(lambda: tsp_two_opt(nn_ord, dmat), reps=5)
        graph_scaling.append(
            {
                "vertices": v_cnt,
                "edges": net.edge_count,
                "stops": len(stops),
                "dijkstra_ms": t_dijk,
                "nn_tsp_ms": t_nn,
                "two_opt_ms": t_2opt,
            }
        )

    _, hub, _, _, net25 = build_synthetic_network(28, 35, 100, density=0.32, seed=2501410004)
    pool = [loc for loc in net25.locations if loc != hub]
    tsp_quality: list[dict] = []
    for k in [4, 6, 8, 10, 12]:
        stops = pool[:k]
        dmat, _ = all_stops_shortest_paths(net25, [hub] + stops)
        t0 = time.perf_counter()
        nn_ord = tsp_nearest_neighbor(hub, stops, dmat)
        nn_ms = (time.perf_counter() - t0) * 1000.0
        nn_km = tour_distance(nn_ord, dmat)

        t0 = time.perf_counter()
        opt2_ord = tsp_two_opt(nn_ord, dmat)
        opt2_ms = (time.perf_counter() - t0) * 1000.0
        opt2_km = tour_distance(opt2_ord, dmat)

        t0 = time.perf_counter()
        ex_km, _ = tsp_exact_held_karp(hub, stops, dmat)
        ex_ms = (time.perf_counter() - t0) * 1000.0

        tsp_quality.append(
            {
                "stops": k,
                "nn_km": round(nn_km, 2),
                "two_opt_km": round(opt2_km, 2),
                "exact_km": round(ex_km, 2),
                "nn_ratio": round(nn_km / ex_km, 4) if ex_km else 1.0,
                "two_opt_ratio": round(opt2_km / ex_km, 4) if ex_km else 1.0,
                "nn_ms": round(nn_ms, 4),
                "two_opt_ms": round(opt2_ms, 4),
                "exact_ms": round(ex_ms, 4),
            }
        )
    return {"graph_scaling": graph_scaling, "tsp_quality": tsp_quality}


def run_pipeline_experiment() -> list[dict]:
    cases = [
        ("Small\n(7L, 8S, W=18)", *load_dataset(BASE / "data" / "delhi_campus_small.json")),
        ("Medium\n(13L, 20S, W=50)", *load_dataset(BASE / "data" / "ncr_regional_medium.json")),
        ("Large\n(65L, 220S, W=160)", *load_dataset(BASE / "data" / "metro_stress_large.json")),
        ("X-Large\n(160L, 550S, W=320)", *build_synthetic_network(160, 550, 320, density=0.12, seed=999)),
    ]
    rows: list[dict] = []
    for tag, title, hub, cap, shipments, net in cases:
        runs = [run_courier_planner(shipments, net, hub, cap, scenario_title=title, retain_dp_table=False) for _ in range(3)]
        rows.append(
            {
                "label": tag,
                "title": title,
                "locations": net.vertex_count,
                "shipments": len(shipments),
                "capacity": cap,
                "sorting_ms": round(sum(r.stage_timings_ms["sorting_ms"] for r in runs) / 3, 4),
                "knapsack_dp_ms": round(sum(r.stage_timings_ms["knapsack_dp_ms"] for r in runs) / 3, 4),
                "dijkstra_tsp_ms": round(sum(r.stage_timings_ms["dijkstra_tsp_ms"] for r in runs) / 3, 4),
                "total_ms": round(sum(r.stage_timings_ms["total_ms"] for r in runs) / 3, 4),
            }
        )
    return rows


def _clean_ax(ax) -> None:
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def draw_charts(data: dict) -> None:
    # 1. Sorting
    fig, ax = plt.subplots(figsize=(9, 5.1), dpi=180)
    s_rows = data["sorting"]
    ns = [r["n"] for r in s_rows]
    ax.plot(ns, [r["selection_ms"] for r in s_rows], "o-", lw=2.2, color="#be123c", label="Selection Sort O(n^2)")
    ax.plot(ns, [r["median3_quick_ms"] for r in s_rows], "s-", lw=2.2, color="#d97706", label="Median-3 Quick Sort O(n log n)")
    ax.plot(ns, [r["bottom_up_merge_ms"] for r in s_rows], "^-", lw=2.2, color="#0f766e", label="Bottom-Up Merge Sort (Stable)")
    ax.plot(ns, [r["timsort_ms"] for r in s_rows], "D--", lw=2.0, color="#4338ca", label="Python Timsort")
    ax.set_yscale("log")
    ax.set_title("Sorting Runtime Comparison Across Shipment Counts (Log Scale)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Number of Shipments (n)")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.legend(frameon=True)
    _clean_ax(ax)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "01_sorting_scaling.png", dpi=180)
    plt.close(fig)

    # 2. Knapsack
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=180)
    vn = data["knapsack"]["vary_n"]
    ax1.plot([r["n"] for r in vn], [r["dp_2d_ms"] for r in vn], "o-", lw=2.2, color="#0f766e", label="2D Table DP O(nW)")
    ax1.plot([r["n"] for r in vn], [r["dp_1d_ms"] for r in vn], "s-", lw=2.2, color="#4338ca", label="1D Space-Opt DP O(W)")
    ax1.set_title("Knapsack DP vs Shipment Count (W=180)", fontweight="bold")
    ax1.set_xlabel("Shipments (n)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.legend(frameon=True)
    _clean_ax(ax1)

    vw = data["knapsack"]["vary_w"]
    ax2.plot([r["capacity"] for r in vw], [r["dp_2d_ms"] for r in vw], "o-", lw=2.2, color="#be123c", label="2D Table DP O(nW)")
    ax2.plot([r["capacity"] for r in vw], [r["dp_1d_ms"] for r in vw], "s-", lw=2.2, color="#d97706", label="1D Space-Opt DP O(W)")
    ax2.set_title("Knapsack DP vs Capacity W (n=110)", fontweight="bold")
    ax2.set_xlabel("Truck Capacity W (kg)")
    ax2.set_ylabel("Runtime (ms)")
    ax2.legend(frameon=True)
    _clean_ax(ax2)

    fig.suptitle("0/1 Knapsack Dynamic Programming Scaling Analysis", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "02_knapsack_dp_scaling.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 3. Routing & TSP Quality
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=180)
    gs = data["routing"]["graph_scaling"]
    ax1.plot([r["vertices"] for r in gs], [r["dijkstra_ms"] for r in gs], "o-", lw=2.2, color="#4338ca", label="Dijkstra APSP (<=16 stops)")
    ax1.plot([r["vertices"] for r in gs], [r["nn_tsp_ms"] for r in gs], "^-", lw=2.0, color="#0f766e", label="Nearest-Neighbor TSP")
    ax1.plot([r["vertices"] for r in gs], [r["two_opt_ms"] for r in gs], "s-", lw=2.0, color="#d97706", label="2-Opt Improvement")
    ax1.set_title("Dijkstra & TSP Runtime vs Network Size (V)", fontweight="bold")
    ax1.set_xlabel("Road Network Vertices (V)")
    ax1.set_ylabel("Runtime (ms)")
    ax1.legend(frameon=True)
    _clean_ax(ax1)

    tq = data["routing"]["tsp_quality"]
    x = np.arange(len(tq))
    w = 0.26
    ax2.bar(x - w, [r["nn_km"] for r in tq], w, color="#d97706", label="Nearest-Neighbor TSP")
    ax2.bar(x, [r["two_opt_km"] for r in tq], w, color="#4338ca", label="NN + 2-Opt")
    ax2.bar(x + w, [r["exact_km"] for r in tq], w, color="#0f766e", label="Held-Karp Exact TSP")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"k={r['stops']}" for r in tq])
    ax2.set_title("TSP Tour Distance: Heuristic vs 2-Opt vs Exact", fontweight="bold")
    ax2.set_xlabel("Unique Delivery Stops (k)")
    ax2.set_ylabel("Tour Distance (km)")
    ax2.legend(frameon=True)
    _clean_ax(ax2)

    fig.suptitle("Graph Shortest Paths & TSP Approximation Quality", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "03_routing_tsp_analysis.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # 4. Pipeline breakdown
    fig, ax = plt.subplots(figsize=(9.4, 5.1), dpi=180)
    pr = data["pipeline"]
    x = np.arange(len(pr))
    s_v = np.array([r["sorting_ms"] for r in pr])
    k_v = np.array([r["knapsack_dp_ms"] for r in pr])
    r_v = np.array([r["dijkstra_tsp_ms"] for r in pr])
    bw = 0.5
    ax.bar(x, s_v, bw, color="#0f766e", label="Phase 2A: Bottom-Up Merge Sort")
    ax.bar(x, k_v, bw, bottom=s_v, color="#4338ca", label="Phase 2B: 0/1 Knapsack DP")
    ax.bar(x, r_v, bw, bottom=s_v + k_v, color="#d97706", label="Phase 3: Dijkstra + NN-TSP")
    totals = s_v + k_v + r_v
    for xi, tot in zip(x, totals):
        ax.text(xi, tot + max(totals) * 0.02, f"{tot:.2f} ms", ha="center", va="bottom", fontweight="bold", fontsize=9.5)
    ax.set_xticks(x)
    ax.set_xticklabels([r["label"] for r in pr])
    ax.set_ylim(0, max(totals) * 1.18)
    ax.set_title("End-to-End Pipeline Stage Breakdown Across Dataset Scales", fontsize=13, fontweight="bold")
    ax.set_ylabel("Average Execution Time (ms)")
    ax.legend(frameon=True)
    _clean_ax(ax)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "04_pipeline_stage_timings.png", dpi=180)
    plt.close(fig)

    # 5. Route Maps
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8), dpi=180)
    cfgs = [
        ("South Delhi Campus (W=18 kg, NN Route)", BASE / "data" / "delhi_campus_small.json", False),
        ("Delhi-Noida Regional (W=50 kg, NN + 2-Opt)", BASE / "data" / "ncr_regional_medium.json", True),
    ]
    for ax, (title, path, opt2) in zip(axes, cfgs):
        _, hub, cap, shipments, net = load_dataset(path)
        summary = run_courier_planner(shipments, net, hub, cap, retain_dp_table=False, use_two_opt=opt2)
        visited = set(summary.route.visit_order)

        drawn = set()
        for u, nbrs in net.adjacency.items():
            for v, km in nbrs:
                k = tuple(sorted((u, v)))
                if k in drawn:
                    continue
                drawn.add(k)
                ux, uy = net.positions[u]
                vx, vy = net.positions[v]
                ax.plot([ux, vx], [uy, vy], color="#cbd5e1", lw=1.3, zorder=1)
                ax.text((ux + vx) / 2, (uy + vy) / 2, f"{km:g}", fontsize=7.2, color="#64748b",
                        ha="center", va="center", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.75))

        hops = summary.route.road_hops
        for i in range(len(hops) - 1):
            ux, uy = net.positions[hops[i]]
            vx, vy = net.positions[hops[i + 1]]
            ax.annotate("", xy=(vx, vy), xytext=(ux, uy),
                        arrowprops=dict(arrowstyle="-|>", color="#0f766e", lw=2.2, alpha=0.88, shrinkA=6, shrinkB=6), zorder=2)

        for loc in net.locations:
            lx, ly = net.positions[loc]
            if loc == hub:
                ax.scatter(lx, ly, s=180, color="#be123c", marker="s", edgecolors="black", lw=1.0, zorder=4)
            elif loc in visited:
                ax.scatter(lx, ly, s=120, color="#4338ca", marker="o", edgecolors="black", lw=0.9, zorder=4)
            else:
                ax.scatter(lx, ly, s=85, color="#94a3b8", marker="o", edgecolors="#475569", lw=0.8, zorder=3)
            ax.text(lx, ly + 0.45, loc, fontsize=7.8, fontweight="bold" if loc in visited else "normal",
                    ha="center", va="bottom", color="#0f172a", zorder=5)

        ax.set_title(
            f"{title}\nRoute: {summary.route.total_km:.2f} km | Loaded: {summary.load_plan.used_weight}/{cap} kg (Val: {summary.load_plan.total_value})",
            fontsize=10.3,
            fontweight="bold",
        )
        ax.set_xlabel("X Coordinate (km)")
        ax.set_ylabel("Y Coordinate (km)")
        ax.margins(0.14)
        _clean_ax(ax)

    fig.suptitle("Delhi-NCR Road Network & Dispatch Route Visualization", fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "05_delhi_ncr_route_maps.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    results = {
        "sorting": run_sorting_experiment(),
        "knapsack": run_knapsack_experiment(),
        "routing": run_routing_experiment(),
        "pipeline": run_pipeline_experiment(),
    }
    (OUT_DIR / "benchmark_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    with (OUT_DIR / "sorting_benchmark.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=results["sorting"][0].keys())
        w.writeheader()
        w.writerows(results["sorting"])

    draw_charts(results)
    print("Mehak benchmarks & charts saved cleanly.")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
