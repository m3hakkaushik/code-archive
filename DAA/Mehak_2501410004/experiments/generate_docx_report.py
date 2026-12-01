"""Generate Mehak's complete Phase 1-5 Capstone Report (.docx)."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BASE = Path(__file__).resolve().parent.parent
OUT_DOCX = BASE / "2501410004_Mehak_DAA_Capstone_Report.docx"


def _fill_cell(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def _heading(doc: Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)


def _table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, text in enumerate(headers):
        c = tbl.rows[0].cells[i]
        c.text = text
        _fill_cell(c, "0F766E")
        for p in c.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_i, row in enumerate(rows):
        cells = tbl.add_row().cells
        bg = "F0FDFA" if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(row):
            cells[c_i].text = str(val)
            _fill_cell(cells[c_i], bg)
            for p in cells[c_i].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9)


def _mono_block(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    r.font.name = "Menlo"
    r.font.size = Pt(7.8)


def _figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.2) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(img_path), width=Inches(width_in))
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in cap.runs:
        r.italic = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)


def main() -> None:
    bench = json.loads((BASE / "outputs" / "benchmark_results.json").read_text(encoding="utf-8"))
    small_trace = (BASE / "outputs" / "traces" / "delhi_campus_small_trace.txt").read_text(encoding="utf-8")

    doc = Document()
    doc.core_properties.author = "Mehak"
    doc.core_properties.title = "Mini-Courier Planner — DAA Capstone Report (2501410004)"
    for sec in doc.sections:
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)

    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p1.add_run("K.R. MANGALAM UNIVERSITY, GURUGRAM, HARYANA\n")
    r1.bold = True
    r1.font.size = Pt(15)
    r1.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("CAPSTONE ASSIGNMENT REPORT: MINI-COURIER PLANNER\n")
    r2.bold = True
    r2.font.size = Pt(14)
    r3 = p2.add_run("Course: Design & Analysis of Algorithms (ETCCDA302)  |  Faculty: Dr. Shweta Agarwal")
    r3.font.size = Pt(10.5)

    _table(
        doc,
        ["Student Name", "Roll Number", "Programme & Branch", "Semester", "Submission Mode"],
        [["Mehak", "2501410004", "B.Tech CSE (Cybersecurity)", "3rd Semester", "Zosima / GitHub"]],
    )
    doc.add_paragraph()

    # Phase 1
    _heading(doc, "Phase 1: Courier Problem Design and Planning (20 Marks)", level=1)
    doc.add_paragraph(
        "The Mini-Courier Planner models an automated Delhi-NCR courier dispatch hub. Given pending "
        "shipments with deadlines, priority tiers, weights, and values, alongside a truck capacity W "
        "and a weighted city road graph G = (V, E), the planner integrates sorting, dynamic programming, "
        "shortest-path graph search, and TSP approximation to produce an optimal load and route."
    )
    _table(
        doc,
        ["Stage", "Data Model", "Algorithm Selected", "Time / Space Complexity"],
        [
            ["Phase 2A: Prioritization", "Shipment(id, dest, weight, value, deadline, priority)", "Bottom-Up Iterative Merge Sort", "O(n log n) time / O(n) space"],
            ["Phase 2B: Box Packing", "Integer weights w_i, values v_i, truck limit W", "0/1 Knapsack DP (2D & 1D)", "O(nW) time / O(nW) or O(W)"],
            ["Phase 3A: Graph Paths", "RoadNetwork adjacency list with km weights", "Dijkstra (Binary Min-Heap)", "O(k(V + E) log V) time / O(V)"],
            ["Phase 3B: Route Order", "All-stops shortest-path distance matrix", "Nearest-Neighbor TSP (+ 2-Opt)", "O(k^2) NN / O(I*k^2) 2-Opt"],
        ],
    )

    # Phase 2
    _heading(doc, "Phase 2: Package Prioritization and Box Filling (20 Marks)", level=1)
    doc.add_paragraph(
        "Shipments are prioritized using Bottom-Up Iterative Merge Sort with composite key "
        "(deadline, priority, -value/weight, shipment_id), guaranteeing O(n log n) performance without "
        "recursion stack limits while preserving stability. Next, 0/1 Knapsack DP constructs an "
        "(n+1) x (W+1) matrix and backtracks from dp[n][W] to select the optimal shipment subset."
    )
    doc.add_paragraph(
        "Why DP over Greedy: On South Delhi Campus Express (W = 18 kg), a Greedy Value/Weight heuristic "
        "selects S01 (6 kg, val 72) + S02 (10 kg, val 105) = 16/18 kg and value 177, leaving 2 kg unused. "
        "0/1 Knapsack DP instead packs S01 + S03 + S07 = 18/18 kg (100% utilized) and value 188 (+11 gain). "
        "On Delhi-Noida Regional (W = 50 kg), DP achieves value 870 (50/50 kg) vs Greedy 837 (47/50 kg, +33 gain)."
    )
    _mono_block(doc, small_trace)

    # Phase 3
    _heading(doc, "Phase 3: Route Maker and Graph Processing (20 Marks)", level=1)
    doc.add_paragraph(
        "From Central_Hub and the destinations of loaded shipments, Dijkstra's algorithm builds the "
        "shortest-path distance matrix and road hop paths. Nearest-Neighbor TSP then determines the "
        "round-trip stop sequence. On South Delhi Campus (4 stops including hub), NN-TSP yields the "
        "exact optimal 26.30 km tour. On Delhi-Noida Regional (11 stops), NN-TSP finds 96.90 km, which "
        "2-Opt refines to 73.30 km (matching the Held-Karp exact optimum)."
    )
    _figure(
        doc,
        BASE / "outputs" / "charts" / "05_delhi_ncr_route_maps.png",
        "Figure 1: Road Network & Optimal Dispatch Route Maps (South Delhi Campus & Delhi-Noida Regional).",
        width_in=6.4,
    )

    # Phase 4
    _heading(doc, "Phase 4: Performance Testing and Optimization (20 Marks)", level=1)
    _heading(doc, "4.1 Sorting Scaling (Selection Sort vs Quick Sort vs Merge Sort vs Timsort)", level=2)
    _table(
        doc,
        ["Shipments (n)", "Selection Sort (ms)", "Median-3 Quick (ms)", "Bottom-Up Merge (ms)", "Timsort (ms)"],
        [
            [r["n"], f"{r['selection_ms']:.4f}", f"{r['median3_quick_ms']:.4f}", f"{r['bottom_up_merge_ms']:.4f}", f"{r['timsort_ms']:.4f}"]
            for r in bench["sorting"]
        ],
    )
    _figure(
        doc,
        BASE / "outputs" / "charts" / "01_sorting_scaling.png",
        "Figure 2: Sorting Algorithm Runtime Comparison Across Shipment Counts (Log Scale).",
        width_in=5.8,
    )

    _heading(doc, "4.2 0/1 Knapsack DP Scaling (2D Matrix vs 1D Rolling Array)", level=2)
    _table(
        doc,
        ["Shipments (n)", "Capacity (W)", "2D Table DP (ms)", "1D Space-Opt DP (ms)"],
        [
            [r["n"], r["capacity"], f"{r['dp_2d_ms']:.4f}", f"{r['dp_1d_ms']:.4f}"]
            for r in bench["knapsack"]["vary_n"] + bench["knapsack"]["vary_w"]
        ],
    )
    _figure(
        doc,
        BASE / "outputs" / "charts" / "02_knapsack_dp_scaling.png",
        "Figure 3: Pseudo-Polynomial O(nW) Scaling for 2D vs 1D Space-Optimized Knapsack DP.",
        width_in=6.3,
    )

    _heading(doc, "4.3 Dijkstra Graph Scaling & TSP Approximation Quality", level=2)
    _table(
        doc,
        ["Stops (k)", "NN Tour (km)", "NN+2-Opt (km)", "Held-Karp Exact (km)", "NN Ratio", "2-Opt Ratio", "NN (ms)", "Exact (ms)"],
        [
            [
                r["stops"], r["nn_km"], r["two_opt_km"], r["exact_km"],
                f"{r['nn_ratio']:.3f}x", f"{r['two_opt_ratio']:.3f}x",
                f"{r['nn_ms']:.4f}", f"{r['exact_ms']:.4f}",
            ]
            for r in bench["routing"]["tsp_quality"]
        ],
    )
    _figure(
        doc,
        BASE / "outputs" / "charts" / "03_routing_tsp_analysis.png",
        "Figure 4: Dijkstra Runtime vs Graph Vertices and TSP Tour Distance Comparison.",
        width_in=6.3,
    )

    _heading(doc, "4.4 End-to-End Pipeline Breakdown & Optimization Insights", level=2)
    _table(
        doc,
        ["Scenario", "Size (V / n / W)", "Sorting (ms)", "Knapsack DP (ms)", "Dijkstra+TSP (ms)", "Total (ms)"],
        [
            [
                r["title"], f"{r['locations']} / {r['shipments']} / {r['capacity']} kg",
                f"{r['sorting_ms']:.4f}", f"{r['knapsack_dp_ms']:.4f}",
                f"{r['dijkstra_tsp_ms']:.4f}", f"{r['total_ms']:.4f}",
            ]
            for r in bench["pipeline"]
        ],
    )
    _figure(
        doc,
        BASE / "outputs" / "charts" / "04_pipeline_stage_timings.png",
        "Figure 5: End-to-End Pipeline Stage Timing Breakdown Across Small to X-Large Scenarios.",
        width_in=5.8,
    )
    doc.add_paragraph(
        "Optimization Summary:\n"
        "1. 2-Opt Local Search: On Delhi-Noida Regional (11 stops), NN-TSP produces a 96.90 km tour "
        "(1.322x of optimal), which 2-Opt refines directly to the 73.30 km Held-Karp exact optimum. "
        "At k=12 synthetic stops, NN-TSP and 2-Opt finish in 0.0073 ms (within 1.51% of Held-Karp's 79.69 km) "
        "while avoiding Held-Karp's 16.6990 ms exponential O(k^2 2^k) cost.\n"
        "2. 1D Rolling Knapsack Array: Cuts DP memory from O(nW) to O(W) and speeds up value computation.\n"
        "3. Future Extensions: Multi-trip bin packing for postponed parcels, A* spatial heuristic for large road maps, "
        "and time-window constraints (VRPTW)."
    )

    # Phase 5
    _heading(doc, "Phase 5: Verification, Execution Traces & Screenshots (20 Marks)", level=1)
    doc.add_paragraph(
        "All 11 automated tests in tests/test_courier_app.py pass, validating Bottom-Up Merge Sort stability, "
        "0/1 Knapsack optimality over Greedy V/W and parity with brute-force, Dijkstra path extraction, "
        "TSP tour invariants, and end-to-end runs on all three datasets."
    )
    _figure(
        doc,
        BASE / "outputs" / "screenshots" / "01_pytest_suite.png",
        "Screenshot 1: Pytest Verification Suite (11/11 Tests Passing).",
        width_in=6.2,
    )
    _figure(
        doc,
        BASE / "outputs" / "screenshots" / "02_delhi_campus_dp_trace.png",
        "Screenshot 2: South Delhi Campus Execution with DP Matrix & Greedy Comparison.",
        width_in=6.2,
    )
    _figure(
        doc,
        BASE / "outputs" / "screenshots" / "03_ncr_regional_trace.png",
        "Screenshot 3: Delhi-Noida Regional Route & TSP Approximation Comparison.",
        width_in=6.2,
    )
    _figure(
        doc,
        BASE / "outputs" / "screenshots" / "04_metro_stress_trace.png",
        "Screenshot 4: Metro NCR Stress Network (65 Locations, 220 Shipments).",
        width_in=6.2,
    )

    doc.save(OUT_DOCX)
    print(f"Saved Mehak report: {OUT_DOCX}")


if __name__ == "__main__":
    main()
