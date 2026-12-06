import { invoke, Channel } from "@tauri-apps/api/core";

export interface ProgressEvent {
  stage: string;
  percent: number;
}

export async function runDesktopCompute(
  bytes: Uint8Array,
  onProgress: (ev: ProgressEvent) => void
): Promise<Uint8Array> {
  const channel = new Channel<ProgressEvent>();
  channel.onmessage = onProgress;
  const buf = await invoke<ArrayBuffer>("process_media_desktop", {
    payload: Array.from(bytes),
    onProgress: channel,
  });
  return new Uint8Array(buf);
}
