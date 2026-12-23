mod slot_writer;
mod state;

use serde::Deserialize;
use serde_json::json;
use slot_writer::SlotWriter;
use state::{QueueStore, SeedTask};
use std::env;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::PathBuf;
use std::thread;

#[derive(Deserialize)]
struct SeedReq { tasks: Vec<SeedTask> }

#[derive(Deserialize)]
struct ClaimReq {
    worker_id: String,
    role: String,
    #[serde(default = "default_ttl")]
    lease_ttl_secs: i64,
}
fn default_ttl() -> i64 { 300 }

#[derive(Deserialize)]
struct WriteSlotReq {
    worker_id: String,
    fencing_token: i64,
    content: String,
}

#[derive(Deserialize)]
struct SubmitReq {
    worker_id: String,
    fencing_token: i64,
    head_sha: String,
    remediation_mode: Option<String>,
    #[serde(default)]
    notes: String,
}

#[derive(Deserialize)]
struct ReviewReq {
    worker_id: String,
    fencing_token: i64,
    council_seat: Option<String>,
    verdict: String,
    #[serde(default)]
    notes: String,
}

fn write_json(stream: &mut TcpStream, status: u16, body: serde_json::Value) {
    let payload = body.to_string();
    let reason = match status {
        200 => "OK",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        409 => "Conflict",
        _ => "Internal Server Error",
    };
    let resp = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
        status, reason, payload.len(), payload
    );
    let _ = stream.write_all(resp.as_bytes());
}

fn handle_client(mut stream: TcpStream, store: QueueStore, writer: SlotWriter, repo_root: PathBuf) {
    let mut reader = BufReader::new(stream.try_clone().expect("clone stream"));
    let mut request_line = String::new();
    if reader.read_line(&mut request_line).is_err() || request_line.is_empty() {
        return;
    }
    let parts: Vec<&str> = request_line.split_whitespace().collect();
    if parts.len() < 2 {
        return write_json(&mut stream, 400, json!({"error": "malformed request"}));
    }
    let (method, path) = (parts[0], parts[1]);

    let mut content_len = 0usize;
    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).unwrap_or(0) == 0 || line == "\r\n" || line == "\n" {
            break;
        }
        if let Some(v) = line.to_ascii_lowercase().strip_prefix("content-length:") {
            content_len = v.trim().parse().unwrap_or(0);
        }
    }
    let mut body_buf = vec![0u8; content_len];
    if content_len > 0 && reader.read_exact(&mut body_buf).is_err() {
        return write_json(&mut stream, 400, json!({"error": "incomplete body"}));
    }

    if method == "GET" && path == "/health" {
        return write_json(&mut stream, 200, json!({"status": "ok", "engine": "dac-queue-d", "version": "2.1.1"}));
    }
    if method == "GET" && path == "/tasks" {
        return match store.list_tasks() {
            Ok(tasks) => write_json(&mut stream, 200, json!({"tasks": tasks})),
            Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
        };
    }
    if method == "POST" && path == "/tasks/seed" {
        return match serde_json::from_slice::<SeedReq>(&body_buf) {
            Ok(req) => match store.seed_tasks(&req.tasks) {
                Ok(n) => write_json(&mut stream, 200, json!({"seeded": n})),
                Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
            },
            Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
        };
    }
    if method == "POST" && path == "/tasks/claim" {
        return match serde_json::from_slice::<ClaimReq>(&body_buf) {
            Ok(req) => match store.claim(&req.worker_id, &req.role, req.lease_ttl_secs) {
                Ok(task) => write_json(&mut stream, 200, json!({"task": task})),
                Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
            },
            Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
        };
    }

    let segs: Vec<&str> = path.trim_start_matches('/').split('/').collect();
    if segs.len() == 2 && segs[0] == "tasks" && method == "GET" {
        return match store.get_task(segs[1]) {
            Ok(t) => write_json(&mut stream, 200, json!({"task": t})),
            Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
        };
    }
    if segs.len() == 3 && segs[0] == "tasks" && method == "POST" {
        let tid = segs[1];
        match segs[2] {
            "write-slot" => match serde_json::from_slice::<WriteSlotReq>(&body_buf) {
                Ok(req) => match store.verify_write_lease(tid, &req.worker_id, req.fencing_token) {
                    Ok((rel_path, b_mark, e_mark)) => match writer.write_slot(
                        &repo_root, &rel_path, &b_mark, &e_mark, &req.content, req.fencing_token
                    ) {
                        Ok(()) => write_json(&mut stream, 200, json!({"written": true, "file_path": rel_path})),
                        Err(msg) => write_json(&mut stream, 400, json!({"error": msg})),
                    },
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
                Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
            },
            "submit" => match serde_json::from_slice::<SubmitReq>(&body_buf) {
                Ok(req) => match store.submit_implementation(
                    tid, &req.worker_id, req.fencing_token, &req.head_sha,
                    req.remediation_mode.as_deref(), &req.notes
                ) {
                    Ok(t) => write_json(&mut stream, 200, json!({"task": t})),
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
                Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
            },
            "review" => match serde_json::from_slice::<ReviewReq>(&body_buf) {
                Ok(req) => match store.submit_review(
                    tid, &req.worker_id, req.fencing_token,
                    req.council_seat.as_deref(), &req.verdict, &req.notes
                ) {
                    Ok(t) => write_json(&mut stream, 200, json!({"task": t})),
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
                Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
            },
            _ => write_json(&mut stream, 404, json!({"error": "unknown task action"})),
        }
        return;
    }
    write_json(&mut stream, 404, json!({"error": "route not found"}));
}

fn main() {
    let addr = env::var("DAC_QUEUE_ADDR").unwrap_or_else(|_| "127.0.0.1:7878".into());
    let db_path = PathBuf::from(env::var("DAC_QUEUE_DB").unwrap_or_else(|_| ".agents/dag/queue.sqlite".into()));
    let repo_root = PathBuf::from(env::var("DAC_REPO_ROOT").unwrap_or_else(|_| ".".into()));

    if let Some(parent) = db_path.parent() {
        let _ = std::fs::create_dir_all(parent);
    }
    let store = QueueStore::open(&db_path).expect("failed to open SQLite WAL queue");
    let writer = SlotWriter::new();
    let listener = TcpListener::bind(&addr).expect("failed to bind dac-queue-d");
    eprintln!("dac-queue-d v2.1.1 listening on http://{} (db={})", addr, db_path.display());

    for incoming in listener.incoming() {
        if let Ok(stream) = incoming {
            let s = store.clone();
            let w = writer.clone();
            let r = repo_root.clone();
            thread::spawn(move || handle_client(stream, s, w, r));
        }
    }
}
