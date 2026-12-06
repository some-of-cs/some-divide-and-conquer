#!/usr/bin/env python3
"""Deterministic Playwright Live/CI Browser Verifier & Desktop/Tablet/Mobile Video Recorder (Gate G1 / G-Conform)."""
import argparse
import json
import sys
from pathlib import Path

STANDARD_VIEWPORTS = [
    ("mobile_reflow_320", 320, 568, False),
    ("mobile_390", 390, 844, True),
    ("tablet_768", 768, 1024, True),
    ("desktop_1440", 1440, 900, True),
    ("wide_1920", 1920, 1080, False),
    ("ultrawide_2560", 2560, 1440, False),
]
TV_VIEWPORT = ("smart_tv_4k", 3840, 2160, True)


def run_suite(url: str, out_dir: Path, headed: bool, slow_mo: int, include_tv: bool, rtl: bool) -> dict:
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    viewports = list(STANDARD_VIEWPORTS) + ([TV_VIEWPORT] if include_tv else [])
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed, slow_mo=slow_mo)
        for name, w, h, record_video in viewports:
            ctx_kwargs = {"viewport": {"width": w, "height": h}}
            if record_video:
                ctx_kwargs["record_video_dir"] = str(out_dir / "videos" / name)
                ctx_kwargs["record_video_size"] = {"width": min(w, 1920), "height": min(h, 1080)}
            context = browser.new_context(**ctx_kwargs)
            page = context.new_page()

            console_errors, failed_requests = [], []
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: console_errors.append(str(e)))
            page.on("response", lambda r: failed_requests.append(f"{r.status} {r.url}") if r.status >= 500 else None)

            page.add_init_script(
                "window.__longTasks=[]; new PerformanceObserver(l=>{for(const e of l.getEntries()){if(e.duration>=50)window.__longTasks.push(e.duration);}}).observe({entryTypes:['longtask']});"
            )
            page.goto(url, wait_until="networkidle")
            if rtl:
                page.evaluate("document.documentElement.setAttribute('dir', 'rtl')")
                page.wait_for_timeout(150)

            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            long_tasks = page.evaluate("window.__longTasks || []")
            shot_path = out_dir / "screenshots" / f"{name}{'_rtl' if rtl else ''}.png"
            shot_path.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(shot_path), full_page=True)

            results.append({
                "viewport": name,
                "size": f"{w}x{h}",
                "rtl": rtl,
                "horizontal_overflow": overflow,
                "console_errors": console_errors,
                "http_5xx": failed_requests,
                "long_tasks_over_50ms": long_tasks,
                "screenshot": str(shot_path),
                "video_recorded": record_video,
                "passed": (not overflow) and (len(console_errors) == 0) and (len(failed_requests) == 0) and (len(long_tasks) == 0),
            })
            context.close()
        browser.close()

    all_passed = all(r["passed"] for r in results)
    report = {"url": url, "status": "PASS" if all_passed else "FAIL", "results": results}
    (out_dir / "browser-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Playwright Multi-Viewport & Video E2E Runner")
    parser.add_argument("--url", required=True, help="Target local or staging URL")
    parser.add_argument("--out-dir", default="artifacts/recordings/sprint-1")
    parser.add_argument("--headed", action="store_true", help="Watch live in browser window")
    parser.add_argument("--slow-mo", type=int, default=200)
    parser.add_argument("--smart-tv", action="store_true")
    parser.add_argument("--rtl", action="store_true")
    args = parser.parse_args()

    rep = run_suite(args.url, Path(args.out_dir), args.headed, args.slow_mo, args.smart_tv, args.rtl)
    print(json.dumps(rep, indent=2))
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
