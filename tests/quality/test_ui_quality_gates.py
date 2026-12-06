"""Automated verification for ui_static_linter.py, recommend_ui_luts.py, and ui_design_metrics.py."""
import sys
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO_ROOT / "scripts" / "quality"
LUTS_DIR = REPO_ROOT / "profiles" / "ui-ux-luts"
sys.path.insert(0, str(ENGINE_DIR))

import ui_static_linter
import recommend_ui_luts
import ui_design_metrics


def test_static_linter_catches_slop_and_passes_clean(tmp_path):
    bad = tmp_path / "BadCard.tsx"
    bad.write_text(
        '<div onClick={run} className="bg-[#667eea] w-[347px]"><img src="a.png"/></div>\n'
        '/* css */ margin-left: 12px; outline: none; transition: all 0.3s;\n',
        encoding="utf-8",
    )
    findings = ui_static_linter.lint_file(bad)
    rule_ids = {f["ruleId"] for f in findings}
    assert {"UI002", "UI003", "UI004", "UI005", "UI006", "UI007"}.issubset(rule_ids)

    clean = tmp_path / "CleanButton.css"
    clean.write_text(
        ".btn { background: var(--color-accent); margin-inline-start: 8px; transition: background-color 150ms ease; }\n",
        encoding="utf-8",
    )
    assert ui_static_linter.lint_file(clean) == []


def test_recommender_vetoes_and_ranks_top_10():
    if not (LUTS_DIR / "index.json").exists():
        return
    res = recommend_ui_luts.recommend(
        LUTS_DIR, {"domain": "arabic", "rtl_required": True, "wcag_floor": "AAA", "device": "desktop"}
    )
    assert res["disqualified_count"] > 0
    assert len(res["top_10_recommended"]) > 0
    for item in res["top_10_recommended"]:
        assert item["rtl_ready"] is True
        assert "AAA" in item["wcag_target"]


def test_design_metrics_dom_and_screenshot(tmp_path):
    boxes = [
        {"x": 100, "y": 100, "width": 400, "height": 200},
        {"x": 940, "y": 100, "width": 400, "height": 200},
    ]
    dm = ui_design_metrics.compute_dom_metrics(1440, 900, boxes)
    assert dm["balance"] >= 0.5
    assert dm["overlaps"] == 0

    img_path = tmp_path / "sample.png"
    img = Image.new("RGB", (200, 120), (250, 250, 250))
    for x in range(20, 100):
        for y in range(20, 60):
            img.putpixel((x, y), (21, 94, 239))
    img.save(img_path)
    pm = ui_design_metrics.compute_image_metrics(img_path)
    assert pm["colorfulness_hasler_susstrunk"] > 0
    assert 0.5 < pm["whitespace_ratio"] < 0.95
