use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

/// Per-file mutex registry ensuring strictly serialized single-writer updates
/// to any Hybrid C `shared_slot` file (zero lost-update races).
#[derive(Default, Clone)]
pub struct SlotWriter {
    file_locks: Arc<Mutex<HashMap<PathBuf, Arc<Mutex<()>>>>>,
}

impl SlotWriter {
    pub fn new() -> Self {
        Self::default()
    }

    fn lock_for(&self, path: &Path) -> Arc<Mutex<()>> {
        let mut map = self.file_locks.lock().expect("file_locks poisoned");
        map.entry(path.to_path_buf())
            .or_insert_with(|| Arc::new(Mutex::new(())))
            .clone()
    }

    /// Atomically replaces ONLY the region between `begin_marker` and `end_marker`
    /// using a per-file Mutex and temp-file + `fs::rename` swap.
    pub fn write_slot(
        &self,
        repo_root: &Path,
        rel_path: &str,
        begin_marker: &str,
        end_marker: &str,
        new_body: &str,
        fencing_token: i64,
    ) -> Result<(), String> {
        let full_path = repo_root.join(rel_path);
        let file_mutex = self.lock_for(&full_path);
        let _guard = file_mutex.lock().map_err(|_| "file mutex poisoned".to_string())?;

        let original = fs::read_to_string(&full_path)
            .map_err(|e| format!("failed to read {}: {}", full_path.display(), e))?;

        let start_idx = original
            .find(begin_marker)
            .ok_or_else(|| format!("missing begin marker '{}' in {}", begin_marker, rel_path))?;
        let after_begin = start_idx + begin_marker.len();
        let rel_end = original[after_begin..]
            .find(end_marker)
            .ok_or_else(|| format!("missing end marker '{}' in {}", end_marker, rel_path))?;
        let end_idx = after_begin + rel_end;

        let mut updated = String::with_capacity(original.len() + new_body.len() + 16);
        updated.push_str(&original[..after_begin]);
        updated.push('\n');
        updated.push_str(new_body.trim_end());
        updated.push('\n');
        updated.push_str(&original[end_idx..]);

        let tmp_path = full_path.with_extension(format!("tmp.{}.slot", fencing_token));
        fs::write(&tmp_path, updated)
            .map_err(|e| format!("failed to write temp file: {}", e))?;
        fs::rename(&tmp_path, &full_path)
            .map_err(|e| format!("atomic rename failed: {}", e))?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    #[test]
    fn replaces_only_target_slot_atomically() {
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let dir = std::env::temp_dir().join(format!("dac_slot_test_{}", nonce));
        fs::create_dir_all(&dir).unwrap();
        let file = dir.join("shared.rs");
        fs::write(
            &file,
            "// @slot:begin s1\nfn a() { todo!() }\n// @slot:end s1\n\n// @slot:begin s2\nfn b() { todo!() }\n// @slot:end s2\n",
        ).unwrap();

        let writer = SlotWriter::new();
        writer
            .write_slot(&dir, "shared.rs", "// @slot:begin s1", "// @slot:end s1", "fn a() -> i32 { 42 }", 7)
            .unwrap();

        let out = fs::read_to_string(&file).unwrap();
        assert!(out.contains("fn a() -> i32 { 42 }"));
        assert!(out.contains("fn b() { todo!() }"));
        let _ = fs::remove_dir_all(&dir);
    }
}
