#!/usr/bin/env python3
"""Zero-AI Deterministic Static UI/UX & Anti-Slop Linter (Gate G-Conform — GUI Pipeline)."""
import argparse
import json
import re
import sys
from pathlib import Path

RULES = [
    ("UI001", "error", "Raw hex color literal outside tokens.css (use W3C DTCG var(--*) semantic tokens)", re.compile(r"#[0-9a-fA-F]{3,8}\b")),
    ("UI002", "error", "Physical directional CSS property breaks RTL (use logical margin-inline/padding-inline/inset-inline/text-align:start)", re.compile(r"\b(margin-left|margin-right|padding-left|padding-right|border-left|border-right)\s*:|text-align\s*:\s*(left|right)\b")),
    ("UI003", "error", "Focus indicator stripped (outline: none/0 violates WCAG 2.4.13)", re.compile(r"\boutline\s*:\s*(none|0)\b")),
    ("UI004", "error", "Anti-slop sluggish animation: 'transition: all' is forbidden (specify explicit properties)", re.compile(r"\btransition\s*:\s*all\b")),
    ("UI005", "error", "Arbitrary Tailwind escape hatch bypasses design tokens (e.g. bg-[#...], w-[347px])", re.compile(r"\b(?:bg|text|border|w|h|p|m|px|py|mx|my)-\[(?:#[0-9a-fA-F]{3,8}|\d+px)\]")),
    ("UI006", "error", "Clickable non-semantic <div>/<span> (use native <button> or <a href> for keyboard/ARIA)", re.compile(r"<(?:div|span)\b[^>]*\bonClick\s*=")),
    ("UI007", "error", "<img> element missing alt attribute (WCAG 1.1.1)", re.compile(r"<img\b(?![^>]*\balt\s*=)[^>]*>")),
]

SUPPORTED_EXTS = {".css", ".scss", ".html", ".jsx", ".tsx", ".vue", ".svelte"}


def lint_file(path: Path) -> list[dict]:
    if path.name in {"tokens.css", "tokens.scss"} or path.suffix not in SUPPORTED_EXTS:
        return []
    findings = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for lineno, line in enumerate(lines, start=1):
        for rule_id, severity, msg, pattern in RULES:
            if rule_id in {"UI001", "UI002", "UI003", "UI004"} and path.suffix in {".jsx", ".tsx", ".html"} and rule_id == "UI001" and "tokens" in path.name:
                continue
            if pattern.search(line):
                findings.append({
                    "ruleId": rule_id,
                    "level": severity,
                    "file": str(path),
                    "line": lineno,
                    "message": msg,
                    "snippet": line.strip()[:120],
                })
    return findings


def to_sarif(findings: list[dict]) -> dict:
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "some-divide-and-conquer-ui-static-linter", "version": "2.0.0"}},
            "results": [
                {
                    "ruleId": f["ruleId"],
                    "level": f["level"],
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": f["file"]}, "region": {"startLine": f["line"]}}}],
                }
                for f in findings
            ],
        }],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic UI/UX static & anti-slop linter")
    parser.add_argument("paths", nargs="+", help="Files or directories to scan")
    parser.add_argument("--out-json", help="Write JSON report path")
    parser.add_argument("--out-sarif", help="Write SARIF 2.1.0 report path")
    args = parser.parse_args()

    findings: list[dict] = []
    for raw in args.paths:
        p = Path(raw)
        targets = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file())
        for t in targets:
            findings.extend(lint_file(t))

    report = {"status": "PASS" if not findings else "FAIL", "total_findings": len(findings), "findings": findings}
    if args.out_json:
        Path(args.out_json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.out_sarif:
        Path(args.out_sarif).write_text(json.dumps(to_sarif(findings), indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
