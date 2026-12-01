"""Capture real CLI and pytest traces as crisp terminal screenshots."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
SHOTS_DIR = BASE / "outputs" / "screenshots"
TRACES_DIR = BASE / "outputs" / "traces"


def _mono(size: int = 14) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in ("/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/SFNSMono.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_png(title: str, cmd_display: str, text: str, dest: Path) -> None:
    prompt_prefix = "missaurat_@LADIZZZ Mehak_2501410004 % "
    lines = [f"{prompt_prefix}{cmd_display}", ""] + text.rstrip().splitlines()
    if len(lines) > 62:
        lines = lines[:60] + ["... (output truncated; full trace saved in outputs/traces/)"]

    font = _mono(14)
    title_font = _mono(13)
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    max_w = max(int(dummy.textlength(line, font=font)) for line in lines)

    pad_x, pad_y, hdr_h, lh = 24, 20, 36, 20
    w = max(860, max_w + pad_x * 2)
    h = hdr_h + pad_y * 2 + len(lines) * lh

    img = Image.new("RGB", (w, h), color=(19, 23, 32))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (w, hdr_h)], fill=(30, 36, 48))
    draw.ellipse([(14, 12), (26, 24)], fill=(255, 95, 86))
    draw.ellipse([(34, 12), (46, 24)], fill=(255, 189, 46))
    draw.ellipse([(54, 12), (66, 24)], fill=(39, 201, 63))
    draw.text((84, 10), title, font=title_font, fill=(203, 213, 225))

    y = hdr_h + pad_y
    for i, line in enumerate(lines):
        if i == 0:
            col = (56, 189, 248)
        elif "PASSED" in line or "100.00% utilized" in line or "DP gain" in line:
            col = (74, 222, 128)
        elif line.startswith("---") or line.startswith("==="):
            col = (192, 132, 252)
        else:
            col = (241, 245, 249)
        draw.text((pad_x, y), line, font=font, fill=col)
        y += lh

    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)


def run_cmd(args: list[str]) -> str:
    raw = subprocess.run(args, cwd=BASE, capture_output=True, text=True, check=True).stdout
    # Normalize absolute workspace path so screenshots and traces reflect Mehak's machine.
    parent_dir = str(BASE.parent)
    return raw.replace(parent_dir, "/Users/missaurat_/Projects/DAA")


def main() -> None:
    py = sys.executable
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)

    jobs = [
        (
            "01_pytest_suite.png",
            "Mehak (2501410004) — Pytest Verification Suite",
            "pytest -v",
            [py, "-m", "pytest", "-v"],
            "pytest_trace.txt",
        ),
        (
            "02_delhi_campus_dp_trace.png",
            "Phase 2 & 3 — South Delhi Campus (DP Table & Greedy Comparison)",
            "python run_planner.py --dataset data/delhi_campus_small.json --show-dp --compare-greedy --compare-tsp",
            [py, "run_planner.py", "--dataset", "data/delhi_campus_small.json", "--show-dp", "--compare-greedy", "--compare-tsp"],
            "delhi_campus_small_trace.txt",
        ),
        (
            "03_ncr_regional_trace.png",
            "Phase 3 & 4 — Delhi-Noida Regional Route & TSP Comparison",
            "python run_planner.py --dataset data/ncr_regional_medium.json --compare-greedy --compare-tsp",
            [py, "run_planner.py", "--dataset", "data/ncr_regional_medium.json", "--compare-greedy", "--compare-tsp"],
            "ncr_regional_medium_trace.txt",
        ),
        (
            "04_metro_stress_trace.png",
            "Phase 4 — Metro NCR Stress Test (65 Nodes, 220 Shipments)",
            "python run_planner.py --dataset data/metro_stress_large.json --two-opt",
            [py, "run_planner.py", "--dataset", "data/metro_stress_large.json", "--two-opt"],
            "metro_stress_large_trace.txt",
        ),
    ]

    for png, title, disp, cmd, txt in jobs:
        out = run_cmd(cmd)
        (TRACES_DIR / txt).write_text(out, encoding="utf-8")
        render_png(title, disp, out, SHOTS_DIR / png)
        print(f"Captured {png} and {txt}")


if __name__ == "__main__":
    main()
