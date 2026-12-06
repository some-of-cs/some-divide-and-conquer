uniffi::setup_scaffolding!();

#[derive(Debug, thiserror::Error, uniffi::Error)]
pub enum MobileComputeError {
    #[error("Compute failed: {msg}")]
    Failed { msg: String },
}

/// Exported via UniFFI to Swift (iOS) and Kotlin JNI (Android) for Expo Native Modules.
/// Runs on native background dispatcher; never blocks React Native JS thread.
#[uniffi::export]
pub fn process_media_native(input: Vec<u8>) -> Result<Vec<u8>, MobileComputeError> {
    compute_core::process_payload_bytes(&input)
        .map_err(|e| MobileComputeError::Failed { msg: e.to_string() })
}
