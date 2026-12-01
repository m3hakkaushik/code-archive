# Mini-Courier Planner — DAA Capstone Assignment

**University:** K.R. Mangalam University, Gurugram, Haryana  
**Course:** Design & Analysis of Algorithms (`ETCCDA302`)  
**Faculty:** Dr. Shweta Agarwal  
**Student Name:** Mehak  
**Roll No:** `2501410004`  
**Branch & Semester:** B.Tech CSE (Cybersecurity) — 3rd Semester  

---

## 1. Overview & Original Design Choices

This implementation of the **Mini-Courier Planner** models a Delhi-NCR urban dispatch hub using four integrated algorithmic stages:

1. **Bottom-Up Iterative Merge Sort (`courier_app/prioritizer.py`):** Orders pending shipments by `(deadline, priority, -value/weight, shipment_id)` in guaranteed $O(n \log n)$ time without recursion overhead, while preserving stability. Benchmarked against Median-of-Three Quick Sort, Selection Sort ($O(n^2)$ baseline), and Python Timsort.
2. **0/1 Knapsack Dynamic Programming (`courier_app/packer.py`):** Computes the exact value-maximizing load within truck capacity $W$ in $O(n \cdot W)$ time, with full DP matrix backtracking, $O(W)$ rolling-array space optimization, and a Greedy Value/Weight baseline comparison showing why greedy fails on indivisible shipments.
3. **Dijkstra Shortest-Path Matrix (`courier_app/router.py`):** Runs binary min-heap Dijkstra from `Central_Hub` and all active delivery stops ($O(k(V + E) \log V)$) to build shortest road distances and hop-by-hop routes.
4. **Nearest-Neighbor TSP & 2-Opt Refinement (`courier_app/router.py`):** Constructs a closed delivery tour in $O(k^2)$ time and optionally applies 2-Opt local search, benchmarked against exact Held-Karp bitmask DP ($O(k^2 2^k)$).

---

## 2. Folder Layout

```text
Mehak_2501410004/
├── run_planner.py                            # CLI entry point
├── pyproject.toml                            # Pytest configuration
├── requirements.txt                          # Python dependencies
├── README.md                                 # Documentation
├── 2501410004_Mehak_DAA_Capstone_Report.docx # Complete Phase 1–5 submission report
├── courier_app/
│   ├── __init__.py
│   ├── schema.py                             # Shipment, RoadNetwork, JSON & synthetic generators
│   ├── prioritizer.py                        # Bottom-Up Merge Sort, Median-3 Quick Sort, Selection Sort
│   ├── packer.py                             # 2D & 1D 0/1 Knapsack DP, Greedy V/W, Brute-force verifier
│   ├── router.py                             # Dijkstra SSSP, NN-TSP, 2-Opt, Held-Karp exact TSP
│   ├── engine.py                             # End-to-end pipeline + stage timing telemetry
│   └── runner.py                             # CLI parser & formatted trace output
├── data/
│   ├── delhi_campus_small.json               # 7 locations, 8 shipments, W=18 kg
│   ├── ncr_regional_medium.json              # 13 locations, 20 shipments, W=50 kg
│   └── metro_stress_large.json               # 65 locations, 220 shipments, W=160 kg
├── experiments/
│   ├── run_benchmarks.py                     # Scaling benchmarks & matplotlib charts
│   ├── capture_screenshots.py                # Terminal screenshot & trace exporter
│   └── generate_docx_report.py               # Builds the .docx capstone report
├── tests/
│   └── test_courier_app.py                   # 11 pytest unit & integration tests
└── outputs/
    ├── benchmark_results.json
    ├── sorting_benchmark.csv
    ├── charts/                               # 5 PNG charts & route maps
    ├── screenshots/                          # 4 terminal execution PNGs
    └── traces/                               # Saved CLI & pytest traces
```

---

## 3. Running the Project

```bash
cd Mehak_2501410004

# Run automated tests
pytest -v

# Small hand-traceable dataset (with DP matrix, Greedy & TSP comparisons)
python3 run_planner.py --dataset data/delhi_campus_small.json --show-dp --compare-greedy --compare-tsp

# Medium Delhi-Noida dataset
python3 run_planner.py --dataset data/ncr_regional_medium.json --compare-greedy --compare-tsp

# Large NCR stress dataset with 2-Opt route refinement
python3 run_planner.py --dataset data/metro_stress_large.json --two-opt

# Regenerate benchmarks, charts, screenshots, and report
python3 experiments/run_benchmarks.py
python3 experiments/capture_screenshots.py
python3 experiments/generate_docx_report.py
```

---

## 4. Key Observed Results

| Scenario | Size (Nodes / Shipments / Cap) | Loaded (Util %) | DP Value (vs Greedy) | NN Tour (km) | 2-Opt Tour (km) | Total Runtime |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `delhi_campus_small.json` | 7 / 8 / 18 kg | 18/18 kg (100.00%) | 188 (vs 177, +11) | 26.30 km | 26.30 km (Exact) | 0.0545 ms |
| `ncr_regional_medium.json` | 13 / 20 / 50 kg | 50/50 kg (100.00%) | 870 (vs 837, +33) | 96.90 km | 73.30 km (Exact) | 0.1429 ms |
| `metro_stress_large.json` | 65 / 220 / 160 kg | 160/160 kg (100.00%) | 5557 | — | 291.60 km (with 2-Opt) | 3.6063 ms |
