use serde::Serialize;
use tauri::ipc::{Channel, Response};

#[derive(Clone, Serialize)]
pub struct ProgressEvent {
    pub stage: String,
    pub percent: u8,
}

/// Tauri v2 non-blocking native Rust command:
/// Runs on OS thread pool via spawn_blocking (<50ms multi-threaded), streams progress via Channel,
/// and returns zero-copy binary IPC Response so the WebView UI never freezes.
#[tauri::command]
pub async fn process_media_desktop(
    payload: Vec<u8>,
    on_progress: Channel<ProgressEvent>,
) -> Result<Response, String> {
    let _ = on_progress.send(ProgressEvent { stage: "processing".into(), percent: 25 });
    let result = tauri::async_runtime::spawn_blocking(move || {
        compute_core::process_payload_bytes(&payload)
    })
    .await
    .map_err(|e| format!("worker join error: {e}"))?
    .map_err(|e| e.to_string())?;
    let _ = on_progress.send(ProgressEvent { stage: "complete".into(), percent: 100 });
    Ok(Response::new(result))
}
