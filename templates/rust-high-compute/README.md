# Rust High-Compute FFI / WASM / Expo / Tauri v2 Templates (`some-divide-and-conquer` v2.0.0)

One pure, `#![forbid(unsafe_code)]` Rust core (`crates/compute-core`) compiled cleanly into every target platform so **heavy tasks (image/media processing, crypto/hashing, parsing, 10k+ row sorting/export) never freeze the main UI thread (`<= 16ms`, `< 50ms` multi-threaded p95)**:

| Target Platform | Bridge Template | Threading Model | Zero-Copy Transport |
| :--- | :--- | :--- | :--- |
| **Web Browser** | `web-wasm-worker/` (`wasm-bindgen`) | Dedicated Web Worker (+ optional `wasm-bindgen-rayon`) | `Transferable ArrayBuffer` |
| **Mobile (Expo iOS/Android + Web)** | `expo-rust-ffi-wasm/` (`uniffi` + Expo Module + WASM web fallback) | Native Swift/Kotlin background thread pool (WASM Worker on Web) | `Vec<u8>` / `Uint8Array` |
| **Desktop (Tauri v2)** | `desktop-tauri-rust/` (`#[tauri::command]` + `spawn_blocking` + `rayon`) | Native OS multi-thread pool | `tauri::ipc::Response` + `Channel` |
| **Python Backend** | `backend-ffi/pyo3-python/` (`pyo3` + `maturin`) | GIL-released (`py.allow_threads`) + `rayon` | `&[u8]` PyBytes |
| **Node.js / Bun Backend** | `backend-ffi/napi-node/` (`napi-rs`) | libuv worker pool (`AsyncTask`) + `rayon` | `napi::bindgen_prelude::Buffer` |
