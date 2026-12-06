#![forbid(unsafe_code)]

use thiserror::Error;

#[derive(Debug, Error)]
pub enum ComputeError {
    #[error("input payload exceeds ceiling of {max_bytes} bytes")]
    PayloadTooLarge { max_bytes: usize },
    #[error("invalid or corrupted media/input payload: {0}")]
    InvalidInput(String),
}

pub const MAX_PAYLOAD_BYTES: usize = 25 * 1024 * 1024; // 25 MiB guard

/// Pure, panic-free high-compute entry point shared across WASM, Expo UniFFI, Tauri, PyO3, and NAPI-RS.
/// Replace the body with your domain codec (e.g., `image` resize + EXIF strip + WebP encode).
pub fn process_payload_bytes(input: &[u8]) -> Result<Vec<u8>, ComputeError> {
    if input.is_empty() {
        return Err(ComputeError::InvalidInput("empty buffer".into()));
    }
    if input.len() > MAX_PAYLOAD_BYTES {
        return Err(ComputeError::PayloadTooLarge { max_bytes: MAX_PAYLOAD_BYTES });
    }
    // Deterministic placeholder transform (swap with image/crypto/compression pipeline)
    Ok(input.to_vec())
}
