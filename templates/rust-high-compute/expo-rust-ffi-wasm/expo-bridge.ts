// Unified Expo facade: Native UniFFI (iOS/Android) + Rust WASM Worker (Expo Web)
import { Platform } from "react-native";
import { requireNativeModule } from "expo-modules-core";

export async function processInBackground(bytes: Uint8Array, uploadUrl?: string): Promise<Uint8Array> {
  if (Platform.OS === "web") {
    return new Promise((resolve, reject) => {
      const worker = new Worker(new URL("../web-wasm-worker/worker.ts", import.meta.url), { type: "module" });
      const id = crypto.randomUUID();
      worker.onmessage = (e) => {
        worker.terminate();
        e.data.ok ? resolve(new Uint8Array(e.data.buffer)) : reject(new Error(e.data.error));
      };
      const copy = bytes.slice().buffer;
      worker.postMessage({ id, buffer: copy, uploadUrl }, [copy]);
    });
  }
  const NativeCompute = requireNativeModule("ExpoRustCompute");
  const result: Uint8Array = await NativeCompute.processMediaNativeAsync(bytes);
  return result;
}
