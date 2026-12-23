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
struct MintTicketReq { assigned_role: String }

#[derive(Deserialize)]
struct SignupReq {
    ticket_id: String,
    runtime_fingerprint: String,
    model_name: String,
    effort_level: String,
}

#[derive(Deserialize)]
struct SeedReq { tasks: Vec<SeedTask> }

#[derive(Deserialize)]
struct ClaimReq {
    session_token: String,
    #[serde(default = "default_ttl")]
    lease_ttl_secs: i64,
}
fn default_ttl() -> i64 { 300 }

#[derive(Deserialize)]
struct WriteSlotReq {
    session_token: String,
    fencing_token: i64,
    content: String,
}

#[derive(Deserialize)]
struct SubmitReq {
    session_token: String,
    fencing_token: i64,
    head_sha: String,
    remediation_mode: Option<String>,
    #[serde(default)]
    notes: String,
}

#[derive(Deserialize)]
struct ReviewReq {
    session_token: String,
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
        401 => "Unauthorized",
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

fn handle_client(
    mut stream: TcpStream,
    store: QueueStore,
    writer: SlotWriter,
    repo_root: PathBuf,
    admin_secret: String,
) {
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
    let mut header_admin = String::new();
    loop {
        let mut line = String::new();
        if reader.read_line(&mut line).unwrap_or(0) == 0 || line == "\r\n" || line == "\n" {
            break;
        }
        let lower = line.to_ascii_lowercase();
        if let Some(v) = lower.strip_prefix("content-length:") {
            content_len = v.trim().parse().unwrap_or(0);
        } else if lower.starts_with("x-dac-admin-secret:") {
            header_admin = line.splitn(2, ':').nth(1).unwrap_or("").trim().to_string();
        }
    }
    let mut body_buf = vec![0u8; content_len];
    if content_len > 0 && reader.read_exact(&mut body_buf).is_err() {
        return write_json(&mut stream, 400, json!({"error": "incomplete body"}));
    }

    if method == "GET" && path == "/health" {
        return write_json(&mut stream, 200, json!({"status": "ok", "engine": "dac-queue-d", "version": "2.2.0"}));
    }
    if method == "POST" && path == "/admin/mint-ticket" {
        if header_admin != admin_secret {
            return write_json(&mut stream, 401, json!({"error": "ADMIN_SECRET_REQUIRED"}));
        }
        return match serde_json::from_slice::<MintTicketReq>(&body_buf) {
            Ok(req) => match store.mint_ticket(&req.assigned_role) {
                Ok(tkt) => write_json(&mut stream, 200, json!({"ticket_id": tkt, "assigned_role": req.assigned_role})),
                Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
            },
            Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
        };
    }
    if method == "POST" && path == "/agents/signup" {
        return match serde_json::from_slice::<SignupReq>(&body_buf) {
            Ok(req) => match store.signup_agent(&req.ticket_id, &req.runtime_fingerprint, &req.model_name, &req.effort_level) {
                Ok(profile) => write_json(&mut stream, 200, json!({"agent": profile})),
                Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
            },
            Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
        };
    }
    if method == "GET" && path == "/agents" {
        return match store.list_agents() {
            Ok(agents) => write_json(&mut stream, 200, json!({"agents": agents})),
            Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
        };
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
            Ok(req) => match store.authenticate(&req.session_token) {
                Ok(agent) => match store.claim(&agent, req.lease_ttl_secs) {
                    Ok(task) => write_json(&mut stream, 200, json!({"agent_id": agent.agent_id, "task": task})),
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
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
                Ok(req) => match store.authenticate(&req.session_token) {
                    Ok(agent) => match store.verify_write_lease(tid, &agent, req.fencing_token) {
                        Ok((rel_path, b_mark, e_mark)) => match writer.write_slot(
                            &repo_root, &rel_path, &b_mark, &e_mark, &req.content, req.fencing_token
                        ) {
                            Ok(()) => write_json(&mut stream, 200, json!({"written": true, "agent_id": agent.agent_id, "file_path": rel_path})),
                            Err(msg) => write_json(&mut stream, 400, json!({"error": msg})),
                        },
                        Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                    },
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
                Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
            },
            "submit" => match serde_json::from_slice::<SubmitReq>(&body_buf) {
                Ok(req) => match store.authenticate(&req.session_token) {
                    Ok(agent) => match store.submit_implementation(
                        tid, &agent, req.fencing_token, &req.head_sha, req.remediation_mode.as_deref(), &req.notes
                    ) {
                        Ok(t) => write_json(&mut stream, 200, json!({"task": t})),
                        Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                    },
                    Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                },
                Err(e) => write_json(&mut stream, 400, json!({"error": e.to_string()})),
            },
            "review" => match serde_json::from_slice::<ReviewReq>(&body_buf) {
                Ok(req) => match store.authenticate(&req.session_token) {
                    Ok(agent) => match store.submit_review(
                        tid, &agent, req.fencing_token, req.council_seat.as_deref(), &req.verdict, &req.notes
                    ) {
                        Ok(t) => write_json(&mut stream, 200, json!({"task": t})),
                        Err(e) => write_json(&mut stream, e.status_code(), json!({"error": e.message()})),
                    },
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
    let admin_secret = env::var("DAC_ADMIN_SECRET").unwrap_or_else(|_| "dev-orchestrator-secret".into());

    if let Some(parent) = db_path.parent() {
        let _ = std::fs::create_dir_all(parent);
    }
    let store = QueueStore::open(&db_path).expect("failed to open SQLite WAL queue");
    let writer = SlotWriter::new();
    let listener = TcpListener::bind(&addr).expect("failed to bind dac-queue-d");
    eprintln!("dac-queue-d v2.2.0 listening on http://{} (db={})", addr, db_path.display());

    for incoming in listener.incoming() {
        if let Ok(stream) = incoming {
            let s = store.clone();
            let w = writer.clone();
            let r = repo_root.clone();
            let sec = admin_secret.clone();
            thread::spawn(move || handle_client(stream, s, w, r, sec));
        }
    }
}
