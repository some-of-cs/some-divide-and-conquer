// Dedicated Web Worker: keeps main UI thread <= 16ms (0 Long Tasks >= 50ms)
import init, { process_in_worker } from "./pkg/web_wasm_worker.js";

let initialized = false;

self.onmessage = async (event: MessageEvent<{ id: string; buffer: ArrayBuffer; uploadUrl?: string }>) => {
  const { id, buffer, uploadUrl } = event.data;
  try {
    if (!initialized) {
      await init();
      initialized = true;
    }
    const processed = process_in_worker(new Uint8Array(buffer));
    if (uploadUrl) {
      // Background upload in worker so route navigation never cancels or freezes UI
      const res = await fetch(uploadUrl, { method: "PUT", body: processed });
      if (!res.ok) throw new Error(`Upload failed with HTTP ${res.status}`);
    }
    const outBuf = processed.buffer;
    self.postMessage({ id, ok: true, buffer: outBuf }, [outBuf]); // Zero-copy Transferable
  } catch (err) {
    self.postMessage({ id, ok: false, error: err instanceof Error ? err.message : String(err) });
  }
};
