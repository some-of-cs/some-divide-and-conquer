use wasm_bindgen::prelude::*;

/// Zero-panic WASM boundary: returns Result<Uint8Array, JsValue> so panics never unwind across FFI.
#[wasm_bindgen]
pub fn process_in_worker(input: &[u8]) -> Result<js_sys::Uint8Array, JsValue> {
    let out = compute_core::process_payload_bytes(input)
        .map_err(|e| JsValue::from_str(&e.to_string()))?;
    Ok(js_sys::Uint8Array::from(out.as_slice()))
}
