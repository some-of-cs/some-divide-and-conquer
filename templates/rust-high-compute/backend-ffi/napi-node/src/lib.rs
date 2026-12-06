use napi::bindgen_prelude::*;
use napi_derive::napi;

/// Executes on libuv background thread pool via NAPI AsyncTask — zero Node.js event-loop blocking.
#[napi]
pub async fn process_payload_node(input: Buffer) -> Result<Buffer> {
    let owned = input.to_vec();
    let out = tokio::task::spawn_blocking(move || compute_core::process_payload_bytes(&owned))
        .await
        .map_err(|e| Error::from_reason(e.to_string()))?
        .map_err(|e| Error::from_reason(e.to_string()))?;
    Ok(Buffer::from(out))
}
