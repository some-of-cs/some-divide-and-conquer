#!/usr/bin/env python3
"""Zero-AI Deterministic UI Design Quality Metrics (Ngo Balance/Equilibrium/Regularity + Hasler-Susstrunk Colorfulness + Shannon Entropy + Whitespace)."""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path


def compute_dom_metrics(viewport_w: float, viewport_h: float, boxes: list[dict]) -> dict:
    """Compute Ngo Balance (BM), Equilibrium (EM), Grid Regularity, Size Economy, and Overlap Count from DOM bounding boxes."""
    if not boxes or viewport_w <= 0 or viewport_h <= 0:
        return {"balance": 1.0, "equilibrium": 1.0, "regularity": 1.0, "distinct_sizes": 0, "overlaps": 0}

    cx_v, cy_v = viewport_w / 2.0, viewport_h / 2.0
    w_left = w_right = w_top = w_bottom = 0.0
    sum_ax = sum_ay = sum_a = 0.0
    x_edges, y_edges, sizes = set(), set(), set()

    for b in boxes:
        x, y, w, h = float(b["x"]), float(b["y"]), float(b["width"]), float(b["height"])
        area = max(w * h, 1.0)
        bx, by = x + w / 2.0, y + h / 2.0
        sum_a += area
        sum_ax += area * bx
        sum_ay += area * by
        if bx < cx_v:
            w_left += area * (cx_v - bx)
        else:
            w_right += area * (bx - cx_v)
        if by < cy_v:
            w_top += area * (cy_v - by)
        else:
            w_bottom += area * (by - cy_v)
        x_edges.add(round(x / 4) * 4)
        y_edges.add(round(y / 4) * 4)
        sizes.add((round(w / 8) * 8, round(h / 8) * 8))

    bm_v = abs(w_left - w_right) / max(w_left, w_right, 1.0)
    bm_h = abs(w_top - w_bottom) / max(w_top, w_bottom, 1.0)
    balance = round(1.0 - (bm_v + bm_h) / 2.0, 4)

    em_x = abs((sum_ax / sum_a) - cx_v) / cx_v
    em_y = abs((sum_ay / sum_a) - cy_v) / cy_v
    equilibrium = round(max(0.0, 1.0 - (em_x + em_y) / 2.0), 4)

    n = len(boxes)
    regularity = round(max(0.0, 1.0 - ((len(x_edges) + len(y_edges)) / (2.0 * max(n, 1)))), 4)

    # Interactive control collision / overlap detector
    overlaps = 0
    for i in range(n):
        a = boxes[i]
        for j in range(i + 1, n):
            b = boxes[j]
            if (a["x"] < b["x"] + b["width"] and a["x"] + a["width"] > b["x"] and
                    a["y"] < b["y"] + b["height"] and a["y"] + a["height"] > b["y"]):
                overlaps += 1

    return {
        "balance": balance,
        "equilibrium": equilibrium,
        "regularity": regularity,
        "distinct_sizes": len(sizes),
        "alignment_points": len(x_edges) + len(y_edges),
        "overlaps": overlaps,
    }


def compute_image_metrics(image_path: Path) -> dict:
    """Compute Hasler-Susstrunk Colorfulness (M), Grayscale Shannon Entropy (H), and Whitespace Ratio from a screenshot."""
    from PIL import Image
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((640, 640))
    pixels = list(img.getdata())
    n = len(pixels)
    if n == 0:
        return {"colorfulness": 0.0, "shannon_entropy": 0.0, "whitespace_ratio": 1.0}

    rg_vals, yb_vals, grays = [], [], []
    bg_color = Counter(pixels).most_common(1)[0][0]
    bg_matches = 0

    for r, g, b in pixels:
        rg_vals.append(r - g)
        yb_vals.append(0.5 * (r + g) - b)
        grays.append(int(0.299 * r + 0.587 * g + 0.114 * b))
        if abs(r - bg_color[0]) <= 6 and abs(g - bg_color[1]) <= 6 and abs(b - bg_color[2]) <= 6:
            bg_matches += 1

    mean_rg = sum(rg_vals) / n
    mean_yb = sum(yb_vals) / n
    std_rg = math.sqrt(sum((v - mean_rg) ** 2 for v in rg_vals) / n)
    std_yb = math.sqrt(sum((v - mean_yb) ** 2 for v in yb_vals) / n)
    colorfulness = round(math.sqrt(std_rg ** 2 + std_yb ** 2) + 0.3 * math.sqrt(mean_rg ** 2 + mean_yb ** 2), 2)

    hist = Counter(grays)
    entropy = round(-sum((c / n) * math.log2(c / n) for c in hist.values()), 3)
    whitespace_ratio = round(bg_matches / n, 4)

    return {
        "colorfulness_hasler_susstrunk": colorfulness,
        "grayscale_shannon_entropy": entropy,
        "whitespace_ratio": whitespace_ratio,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic UI Design Quality Metrics Scorer")
    parser.add_argument("--dom-json", help="JSON with {viewport: {width, height}, boxes: [{x,y,width,height}]}")
    parser.add_argument("--screenshot", help="PNG/WebP screenshot path")
    args = parser.parse_args()

    out = {}
    if args.dom_json:
        d = json.loads(Path(args.dom_json).read_text(encoding="utf-8"))
        out["dom_metrics"] = compute_dom_metrics(d["viewport"]["width"], d["viewport"]["height"], d["boxes"])
    if args.screenshot:
        out["pixel_metrics"] = compute_image_metrics(Path(args.screenshot))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
