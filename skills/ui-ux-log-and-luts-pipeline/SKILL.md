---
name: ui-ux-log-and-luts-pipeline
description: Conditional GUI-only UI/UX engineering pipeline using the Universal Log Baseline, 100 standalone W3C DTCG 2025.10 LUT JSON profiles (79 Ant Design v6.7.2 + ProComponents parity), Hybrid Top-10 LUT Recommendation Matrix, Rust WebAssembly/UniFFI/Tauri background offload, Ngo/AIM/Hasler-Susstrunk design metrics, and 7-viewport Playwright Desktop/Tablet/Mobile video verification. Use ONLY when the project or slice has a GUI.
---
# UI/UX Log & LUTs Pipeline (Conditional GUI-Only)

Eliminate AI design slop by decoupling neutral structural UI ergonomics (Universal Log Standard) from swappable perceptual styling transforms (100 standalone LUT JSON profiles) with deterministic browser and mathematical design quality verification.

## When to Use

- Activate ONLY when `--job-scope` includes a GUI (`full-stack`, `frontend-only`, `ui-ux-only`, `mobile-cross-platform`, `desktop-native`).
- Automatically bypass with zero overhead for `backend-only` APIs, SDKs, microservices, and CLI tools.

## Steps

1. **Confirm Brand, Persona & White-Label Mode**:
   - Ask whether the project uses **Custom Brand + Persona** (WCAG/APCA-verified brand override on top of selected LUT), **White-Label / Multi-Tenant** (brand-neutral Log + W3C DTCG `2025.10` runtime `tenant-theme.resolver.json`), or **Hybrid**.

2. **Run Hybrid Top-10 LUT Recommendation Engine**:
   - Execute `python3 scripts/quality/recommend_ui_luts.py --luts-dir profiles/ui-ux-luts --domain <domain> [--rtl-required] [--wcag-floor AA|AAA] [--device <device>]`.
   - Stage A applies non-overridable deterministic vetoes (RTL, WCAG AAA, kiosk touch targets, regulated trust, print/3G) and 6-dimension weighted scoring.
   - Stage B applies probabilistic brand-fit ranking strictly inside the valid Top 15 to present the **Top 10 Ranked LUTs** with explicit `use_when` and `do_not_use_when` warnings. Lock the choice in `.agents/ui-profile.json`.

3. **Seed Universal Log Baseline + 79-Component LUT Kit**:
   - Seed `PAT-UI-LOG` (semantic HTML5 landmarks, Atomic Design primitives, CSS Logical Properties for RTL/LTR, WCAG 2.2 AA/AAA, APCA `Lc`, 5 mandatory UI states) + chosen LUT `tokens.css` (light/dark palettes, loading skeletons, 8 component motion specs, component edges, 8 fallbacks, 6 error contracts, and all 79 Ant Design v6.7.2 + ProComponents with per-component loading/error/empty/disabled states).

4. **Offload Heavy UI Work to Rust WASM / FFI**:
   - Use `templates/rust-high-compute/` sharing one `#![forbid(unsafe_code)]` Rust core: `web-wasm-worker/` (Web `upload`/media/10k-row sort via `wasm-bindgen` + `OffscreenCanvas` + Transferable `ArrayBuffer`), `expo-rust-ffi-wasm/` (Expo UniFFI + WASM web fallback), or `desktop-tauri-rust/` (Tauri v2 `spawn_blocking` + `Channel`). Keep main UI thread `<= 16ms` (`0` Long Tasks `>= 50ms`).

5. **Run Deterministic UI Quality & Multi-Viewport Playwright Gates**:
   - Run `python3 scripts/quality/ui_static_linter.py` (0 raw hex, 0 physical left/right CSS, 0 `outline:none`, 0 `transition:all`, 0 arbitrary Tailwind escapes, 0 clickable divs).
   - Run `python3 scripts/quality/ui_design_metrics.py` (Ngo Balance/Equilibrium/Regularity + Hasler-Susstrunk Colorfulness + Shannon Entropy + Whitespace Ratio).
   - Run `python3 scripts/quality/browser_e2e_runner.py` (`--headed` live watch or `--headless` CI) across 7 viewports (`320px` reflow through `2560px` ultrawide + opt-in `3840px` Smart TV) in LTR & RTL with `axe-core` WCAG 2.2 and mandatory **Desktop (`1440x900`), Tablet (`768x1024`), and Mobile (`390x844`)** screenshot and video capture.

## Gotchas

- Never override a Stage-A deterministic LUT veto during probabilistic brand ranking.
- Never allow raw hex colors or `transition: all` outside `tokens.css`.
