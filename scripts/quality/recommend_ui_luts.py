#!/usr/bin/env python3
"""Deterministic Stage-A Hard-Veto + 6-Dimension Weighted Top-10 LUT Recommender (GUI Pipeline)."""
import argparse
import json
import sys
from pathlib import Path

REGULATED_DOMAINS = {"fintech", "banking", "clinical", "healthcare", "civic", "legal"}
DISALLOWED_REGULATED_IDS = {"bold-streetwear-brutalist", "kids-playful-learning", "esports-gaming-companion"}
DARK_FIRST_IDS = {"obsidian-devtools-ide", "realtime-trading-terminal", "cinema-streaming-dark", "smart-iot-spatial-control", "esports-gaming-companion"}
COMPACT_DESKTOP_IDS = {"command-palette-workbench", "obsidian-devtools-ide", "realtime-trading-terminal", "observability-apm-trace"}


def evaluate_lut(lut: dict, req: dict) -> tuple[bool, list[str], float]:
    vetoes: list[str] = []
    pid = lut["id"]
    domain = req.get("domain", "").lower()

    # Stage A: Deterministic Hard Disqualification Vetoes (Non-Overridable)
    if req.get("rtl_required") and not lut.get("rtl_ready", False):
        vetoes.append("VETO: Project requires RTL/Arabic support, but LUT is LTR-only.")
    if req.get("wcag_floor", "AA").upper() == "AAA" and "AAA" not in lut.get("wcag_target", ""):
        vetoes.append("VETO: Project requires WCAG 2.2 AAA floor, but LUT targets AA.")
    if req.get("device") in {"kiosk", "mobile_field"} and pid in COMPACT_DESKTOP_IDS:
        vetoes.append("VETO: Ultra-compact desktop LUT violates >=44-64px touch target ergonomics.")
    if domain in REGULATED_DOMAINS and pid in DISALLOWED_REGULATED_IDS:
        vetoes.append("VETO: Playful/brutalist/gaming LUT disallowed on regulated money/clinical/civic UI.")
    if req.get("print_primary") and pid in DARK_FIRST_IDS:
        vetoes.append("VETO: Dark-first LUT disallowed for print-primary documents/reports.")
    if req.get("low_bandwidth_3g") and pid != "low-bandwidth-ultra-lite":
        vetoes.append("VETO: 3G ultra-lite constraint requires zero-bloat system-font LUT (096).")

    if vetoes:
        return False, vetoes, 0.0

    # Stage B (Deterministic Weighted Scoring across 6 dimensions = 100 pts)
    blob = " ".join([
        lut["id"], lut["name"], lut["family"], lut["philosophy"],
        " ".join(lut.get("best_for", [])),
    ]).lower()

    score = 0.0
    # D1: Domain Fit (30%)
    if domain and domain in blob:
        score += 30.0
    elif any(tok in blob for tok in domain.split()):
        score += 20.0
    else:
        score += 8.0

    # D2: Density & Posture (20%)
    posture = req.get("posture", "balanced").lower()
    if posture in blob or (posture == "balanced" and "saas" in blob):
        score += 20.0
    else:
        score += 10.0

    # D3: Accessibility Floor (15%)
    score += 15.0 if "AAA" in lut.get("wcag_target", "") else 11.0

    # D4: RTL & Locale (15%)
    if req.get("rtl_required"):
        score += 15.0 if ("arabic" in pid or "bilingual" in pid) else 10.0
    else:
        score += 12.0 if lut.get("rtl_ready") else 8.0

    # D5: Device & Network (10%)
    device = req.get("device", "desktop").lower()
    score += 10.0 if device in blob else 6.0

    # D6: Brand Tone / Polarity (10%)
    tone = req.get("tone", "").lower()
    score += 10.0 if (tone and tone in blob) else 6.0

    return True, [], round(score, 2)


def recommend(luts_dir: Path, req: dict, top_k: int = 10) -> dict:
    index = json.loads((luts_dir / "index.json").read_text(encoding="utf-8"))
    eligible, disqualified = [], []
    for entry in index["luts"]:
        lut = json.loads((luts_dir / entry["file"]).read_text(encoding="utf-8"))
        ok, vetoes, score = evaluate_lut(lut, req)
        if ok:
            eligible.append({
                "number": lut["number"],
                "id": lut["id"],
                "name": lut["name"],
                "family": lut["family"],
                "file": entry["file"],
                "deterministic_score": score,
                "wcag_target": lut["wcag_target"],
                "rtl_ready": lut["rtl_ready"],
                "use_when": lut.get("governance_rules", {}).get("use_when", lut.get("best_for", [])),
                "do_not_use_when": lut.get("governance_rules", {}).get("do_not_use_when", lut.get("anti_patterns_blocked", [])),
            })
        else:
            disqualified.append({"number": lut["number"], "id": lut["id"], "vetoes": vetoes})

    eligible.sort(key=lambda x: (-x["deterministic_score"], x["number"]))
    return {
        "requirements": req,
        "eligible_count": len(eligible),
        "disqualified_count": len(disqualified),
        "top_10_recommended": eligible[:top_k],
        "disqualified_sample": disqualified[:15],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Top-10 UI/UX LUT Recommender")
    parser.add_argument("--luts-dir", required=True, help="Directory containing 001..100-*.json + index.json")
    parser.add_argument("--domain", default="saas")
    parser.add_argument("--posture", default="balanced")
    parser.add_argument("--wcag-floor", default="AA", choices=["AA", "AAA"])
    parser.add_argument("--rtl-required", action="store_true")
    parser.add_argument("--device", default="desktop")
    parser.add_argument("--tone", default="")
    parser.add_argument("--print-primary", action="store_true")
    parser.add_argument("--low-bandwidth-3g", action="store_true")
    args = parser.parse_args()

    res = recommend(Path(args.luts_dir), vars(args))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
