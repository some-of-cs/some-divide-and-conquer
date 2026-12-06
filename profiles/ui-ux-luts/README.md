# UI/UX Log & 100 Standalone LUT Profiles (`W3C DTCG 2025.10`)

This directory houses the **100 standalone UI/UX LUT profiles** (`001-swiss-precision-saas.json` through `100-print-first-report-web.json`) and `index.json`, engineered to pair with the **Universal Log Baseline (`PAT-UI-LOG`)** for conditional GUI-only projects.

## Coverage per LUT JSON

- **W3C DTCG `2025.10` Tokens**: Light & Dark palettes, WCAG 2.2 AA/AAA + APCA `Lc` contrast floors, typography scales, spacing, radii, shadows, and CSS Logical Properties (`rtl_ready`).
- **79 Ant Design v6.7.2 + ProComponents Parity**: 73 core components + 6 ProComponents (`ProLayout`, `ProForm`, `ProTable`, `ProDescriptions`, `ProList`, `EditableProTable`), each with per-component `loading`, `error`, `empty`, and `disabled` state specifications.
- **Rust WASM / FFI Offload Contracts**: Background media/file upload (`OffscreenCanvas` + Transferable `ArrayBuffer`), Expo UniFFI, and Tauri v2 `spawn_blocking` offload specs keeping the main UI thread `<= 16ms`.
- **Governance Rules**: Explicit `use_when` and `do_not_use_when` rules consumed by `scripts/quality/recommend_ui_luts.py`.

## Full 100-LUT Archive

Download the complete verified 100-LUT JSON bundle (`ui-ux-100-luts.zip`, 100 × 79 components) and unzip into `profiles/ui-ux-luts/`:
- Google Drive Archive: https://drive.google.com/file/d/1LaRHUgpdghzigV64RLB-QI7u5w17_J0F/view?usp=drivesdk
