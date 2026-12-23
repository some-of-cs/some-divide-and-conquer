use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SeedTask {
    pub task_id: String,
    pub tier: String,
    pub parent_task_id: Option<String>,
    pub title: String,
    pub language: String,
    pub write_mode: String,
    pub file_path: String,
    pub slot_marker: Option<String>,
    pub slot_begin: Option<String>,
    pub slot_end: Option<String>,
    #[serde(default)]
    pub depends_on: Vec<String>,
    #[serde(default = "default_priority")]
    pub priority: i64,
    #[serde(default = "default_reviewers")]
    pub required_reviewers: i64,
}

fn default_priority() -> i64 { 50 }
fn default_reviewers() -> i64 { 1 }

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AgentProfile {
    pub agent_number: i64,
    pub agent_id: String,
    pub assigned_role: String, // implementer | reviewer | patcher
    pub model_name: String,
    pub effort_level: String,
    pub runtime_fingerprint: String,
    pub session_token: String,
    pub signed_up_at: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SignOffRecord {
    pub id: i64,
    pub task_id: String,
    pub epoch: i64,
    pub role: String,
    pub agent_id: String,
    pub model_name: String,
    pub effort_level: String,
    pub council_seat: Option<String>,
    pub verdict: Option<String>,
    pub remediation_mode: Option<String>,
    pub head_sha: Option<String>,
    pub fencing_token: i64,
    pub timestamp: i64,
    pub signature_hash: String,
    pub notes: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TaskView {
    pub task_id: String,
    pub tier: String,
    pub title: String,
    pub write_mode: String,
    pub file_path: String,
    pub slot_begin: Option<String>,
    pub slot_end: Option<String>,
    pub status: String,
    pub epoch: i64,
    pub fencing_token: i64,
    pub required_reviewers: i64,
    pub implementer_agent_id: Option<String>,
    pub reviewer_agent_id: Option<String>,
    pub head_sha: Option<String>,
    pub sign_offs: Vec<SignOffRecord>,
}

#[derive(Debug)]
pub enum QueueError {
    Unauthorized(String),
    NotFound(String),
    SelfReviewForbidden(String),
    RoleMismatch(String),
    AlreadyRegistered(String),
    StaleFencingToken(String),
    InvalidTransition(String),
    Db(String),
}

impl QueueError {
    pub fn status_code(&self) -> u16 {
        match self {
            Self::Unauthorized(_) => 401,
            Self::NotFound(_) => 404,
            Self::SelfReviewForbidden(_) | Self::RoleMismatch(_) => 403,
            Self::AlreadyRegistered(_) | Self::StaleFencingToken(_) => 409,
            Self::InvalidTransition(_) => 400,
            Self::Db(_) => 500,
        }
    }
    pub fn message(&self) -> &str {
        match self {
            Self::Unauthorized(s)
            | Self::NotFound(s)
            | Self::SelfReviewForbidden(s)
            | Self::RoleMismatch(s)
            | Self::AlreadyRegistered(s)
            | Self::StaleFencingToken(s)
            | Self::InvalidTransition(s)
            | Self::Db(s) => s,
        }
    }
}

fn now_ts() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0)
}

fn sha256_hex(input: &str, len: usize) -> String {
    let mut h = Sha256::new();
    h.update(input.as_bytes());
    let full = hex::encode(h.finalize());
    full[..len.min(full.len())].to_string()
}

#[derive(Clone)]
pub struct QueueStore {
    conn: Arc<Mutex<Connection>>,
}

impl QueueStore {
    pub fn open(db_path: &Path) -> Result<Self, QueueError> {
        let conn = Connection::open(db_path).map_err(|e| QueueError::Db(e.to_string()))?;
        conn.execute_batch(
            "PRAGMA journal_mode = WAL;
             PRAGMA synchronous = NORMAL;
             PRAGMA busy_timeout = 5000;
             CREATE TABLE IF NOT EXISTS spawn_tickets (
                ticket_id TEXT PRIMARY KEY,
                assigned_role TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
             );
             CREATE TABLE IF NOT EXISTS agents (
                agent_number INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL UNIQUE,
                ticket_id TEXT NOT NULL UNIQUE,
                runtime_fingerprint TEXT NOT NULL UNIQUE,
                assigned_role TEXT NOT NULL,
                model_name TEXT NOT NULL,
                effort_level TEXT NOT NULL,
                session_token TEXT NOT NULL UNIQUE,
                signed_up_at INTEGER NOT NULL
             );
             CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                tier TEXT NOT NULL,
                parent_task_id TEXT,
                title TEXT NOT NULL,
                language TEXT NOT NULL,
                write_mode TEXT NOT NULL,
                file_path TEXT NOT NULL,
                slot_begin TEXT,
                slot_end TEXT,
                status TEXT NOT NULL,
                epoch INTEGER NOT NULL DEFAULT 1,
                fencing_token INTEGER NOT NULL DEFAULT 0,
                priority INTEGER NOT NULL DEFAULT 50,
                required_reviewers INTEGER NOT NULL DEFAULT 1,
                implementer_agent_id TEXT,
                reviewer_agent_id TEXT,
                lease_expires_at INTEGER,
                head_sha TEXT
             );
             CREATE TABLE IF NOT EXISTS task_dependencies (
                task_id TEXT NOT NULL,
                depends_on TEXT NOT NULL,
                PRIMARY KEY (task_id, depends_on)
             );
             CREATE TABLE IF NOT EXISTS sign_offs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                epoch INTEGER NOT NULL,
                role TEXT NOT NULL,
                agent_id TEXT NOT NULL,
                model_name TEXT NOT NULL,
                effort_level TEXT NOT NULL,
                council_seat TEXT,
                verdict TEXT,
                remediation_mode TEXT,
                head_sha TEXT,
                fencing_token INTEGER NOT NULL,
                timestamp INTEGER NOT NULL,
                signature_hash TEXT NOT NULL,
                notes TEXT NOT NULL
             );",
        )
        .map_err(|e| QueueError::Db(e.to_string()))?;
        Ok(Self { conn: Arc::new(Mutex::new(conn)) })
    }

    /// Orchestrator-only: mints a single-use, role-locked signup ticket so subagents cannot Sybil-spawn.
    pub fn mint_ticket(&self, assigned_role: &str) -> Result<String, QueueError> {
        if !matches!(assigned_role, "implementer" | "reviewer" | "patcher") {
            return Err(QueueError::InvalidTransition(format!("invalid role '{}'", assigned_role)));
        }
        let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let ts = now_ts();
        let nanos = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
        let ticket_id = format!("tkt-{}", sha256_hex(&format!("{}:{}:{}", assigned_role, ts, nanos), 20));
        conn.execute(
            "INSERT INTO spawn_tickets (ticket_id, assigned_role, used, created_at) VALUES (?1, ?2, 0, ?3)",
            params![ticket_id, assigned_role, ts],
        ).map_err(|e| QueueError::Db(e.to_string()))?;
        Ok(ticket_id)
    }

    /// One-Time Anti-Sybil Agent Sign-Up: consumes single-use ticket + locks runtime_fingerprint forever.
    /// No logout or re-signup endpoint exists; assigns sequential `agent-1`, `agent-2`, ...
    pub fn signup_agent(
        &self,
        ticket_id: &str,
        runtime_fingerprint: &str,
        model_name: &str,
        effort_level: &str,
    ) -> Result<AgentProfile, QueueError> {
        if runtime_fingerprint.trim().is_empty() {
            return Err(QueueError::InvalidTransition("runtime_fingerprint is required".into()));
        }
        let mut conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let tx = conn.transaction().map_err(|e| QueueError::Db(e.to_string()))?;

        // 1. Block duplicate runtime_fingerprint forever (prevents logout -> re-signup spoofing)
        let fp_exists: i64 = tx.query_row(
            "SELECT COUNT(*) FROM agents WHERE runtime_fingerprint = ?1",
            params![runtime_fingerprint],
            |r| r.get(0),
        ).unwrap_or(0);
        if fp_exists > 0 {
            return Err(QueueError::AlreadyRegistered(format!(
                "AGENT_ALREADY_REGISTERED: runtime '{}' already signed up once; re-signup is forbidden",
                runtime_fingerprint
            )));
        }

        // 2. Verify and atomically consume the orchestrator-minted single-use ticket
        let (assigned_role, used): (String, i64) = tx.query_row(
            "SELECT assigned_role, used FROM spawn_tickets WHERE ticket_id = ?1",
            params![ticket_id],
            |r| Ok((r.get(0)?, r.get(1)?)),
        ).map_err(|_| QueueError::Unauthorized("INVALID_SIGNUP_TICKET".into()))?;
        if used != 0 {
            return Err(QueueError::AlreadyRegistered("TICKET_ALREADY_USED: one-time signup ticket already consumed".into()));
        }

        tx.execute("UPDATE spawn_tickets SET used = 1 WHERE ticket_id = ?1", params![ticket_id])
            .map_err(|e| QueueError::Db(e.to_string()))?;

        let next_num: i64 = tx.query_row("SELECT COALESCE(MAX(agent_number), 0) + 1 FROM agents", [], |r| r.get(0))
            .map_err(|e| QueueError::Db(e.to_string()))?;
        let agent_id = format!("agent-{}", next_num);
        let ts = now_ts();
        let session_token = format!("tok-{}", sha256_hex(&format!("{}:{}:{}:{}", agent_id, ticket_id, runtime_fingerprint, ts), 32));

        tx.execute(
            "INSERT INTO agents
             (agent_number, agent_id, ticket_id, runtime_fingerprint, assigned_role, model_name, effort_level, session_token, signed_up_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)",
            params![next_num, agent_id, ticket_id, runtime_fingerprint, assigned_role, model_name, effort_level, session_token, ts],
        ).map_err(|e| QueueError::Db(e.to_string()))?;

        tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
        Ok(AgentProfile {
            agent_number: next_num,
            agent_id,
            assigned_role,
            model_name: model_name.to_string(),
            effort_level: effort_level.to_string(),
            runtime_fingerprint: runtime_fingerprint.to_string(),
            session_token,
            signed_up_at: ts,
        })
    }

    pub fn authenticate(&self, session_token: &str) -> Result<AgentProfile, QueueError> {
        let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        conn.query_row(
            "SELECT agent_number, agent_id, assigned_role, model_name, effort_level, runtime_fingerprint, session_token, signed_up_at
             FROM agents WHERE session_token = ?1",
            params![session_token],
            |r| Ok(AgentProfile {
                agent_number: r.get(0)?,
                agent_id: r.get(1)?,
                assigned_role: r.get(2)?,
                model_name: r.get(3)?,
                effort_level: r.get(4)?,
                runtime_fingerprint: r.get(5)?,
                session_token: r.get(6)?,
                signed_up_at: r.get(7)?,
            }),
        ).map_err(|_| QueueError::Unauthorized("INVALID_SESSION_TOKEN: agent must sign up via POST /agents/signup".into()))
    }

    pub fn list_agents(&self) -> Result<Vec<AgentProfile>, QueueError> {
        let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let mut stmt = conn.prepare(
            "SELECT agent_number, agent_id, assigned_role, model_name, effort_level, runtime_fingerprint, session_token, signed_up_at
             FROM agents ORDER BY agent_number ASC"
        ).map_err(|e| QueueError::Db(e.to_string()))?;
        let rows = stmt.query_map([], |r| Ok(AgentProfile {
            agent_number: r.get(0)?,
            agent_id: r.get(1)?,
            assigned_role: r.get(2)?,
            model_name: r.get(3)?,
            effort_level: r.get(4)?,
            runtime_fingerprint: r.get(5)?,
            session_token: "[redacted]".into(),
            signed_up_at: r.get(7)?,
        })).map_err(|e| QueueError::Db(e.to_string()))?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn seed_tasks(&self, tasks: &[SeedTask]) -> Result<usize, QueueError> {
        let mut conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let tx = conn.transaction().map_err(|e| QueueError::Db(e.to_string()))?;
        let mut inserted = 0usize;
        for t in tasks {
            let init_status = if t.depends_on.is_empty() { "READY" } else { "PENDING" };
            inserted += tx.execute(
                "INSERT OR IGNORE INTO tasks
                 (task_id, tier, parent_task_id, title, language, write_mode, file_path,
                  slot_begin, slot_end, status, priority, required_reviewers)
                 VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12)",
                params![
                    t.task_id, t.tier, t.parent_task_id, t.title, t.language,
                    t.write_mode, t.file_path, t.slot_begin, t.slot_end,
                    init_status, t.priority, t.required_reviewers.max(1)
                ],
            ).map_err(|e| QueueError::Db(e.to_string()))?;
            for dep in &t.depends_on {
                tx.execute(
                    "INSERT OR IGNORE INTO task_dependencies (task_id, depends_on) VALUES (?1, ?2)",
                    params![t.task_id, dep],
                ).map_err(|e| QueueError::Db(e.to_string()))?;
            }
        }
        tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
        Ok(inserted)
    }

    pub fn claim(&self, agent: &AgentProfile, lease_ttl_secs: i64) -> Result<Option<TaskView>, QueueError> {
        let mut conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let now = now_ts();
        let expires = now + lease_ttl_secs.max(30);
        let tx = conn.transaction().map_err(|e| QueueError::Db(e.to_string()))?;

        tx.execute(
            "UPDATE tasks SET status = 'READY', lease_expires_at = NULL
             WHERE status = 'IN_PROGRESS' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?1",
            params![now],
        ).map_err(|e| QueueError::Db(e.to_string()))?;
        tx.execute(
            "UPDATE tasks SET status = 'IN_REVIEW', reviewer_agent_id = NULL, lease_expires_at = NULL
             WHERE status = 'REVIEWING' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?1",
            params![now],
        ).map_err(|e| QueueError::Db(e.to_string()))?;

        let chosen_id: Option<String> = if agent.assigned_role == "implementer" || agent.assigned_role == "patcher" {
            tx.query_row(
                "SELECT t.task_id FROM tasks t
                 WHERE t.status = 'READY'
                   AND NOT EXISTS (
                       SELECT 1 FROM task_dependencies d
                       JOIN tasks dep ON dep.task_id = d.depends_on
                       WHERE d.task_id = t.task_id AND dep.status NOT IN ('AI_APPROVED', 'MERGED')
                   )
                 ORDER BY t.priority DESC, t.task_id ASC
                 LIMIT 1",
                [],
                |r| r.get(0),
            ).ok()
        } else {
            tx.query_row(
                "SELECT t.task_id FROM tasks t
                 WHERE t.status = 'IN_REVIEW'
                   AND COALESCE(t.implementer_agent_id, '') != ?1
                   AND NOT EXISTS (
                       SELECT 1 FROM sign_offs s
                       WHERE s.task_id = t.task_id
                         AND s.agent_id = ?1
                         AND (s.role IN ('implementer', 'patcher') OR (s.role = 'reviewer' AND s.epoch = t.epoch))
                   )
                 ORDER BY t.priority DESC, t.task_id ASC
                 LIMIT 1",
                params![agent.agent_id],
                |r| r.get(0),
            ).ok()
        };

        let Some(tid) = chosen_id else {
            tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
            return Ok(None);
        };

        if agent.assigned_role == "implementer" || agent.assigned_role == "patcher" {
            tx.execute(
                "UPDATE tasks SET status = 'IN_PROGRESS', fencing_token = fencing_token + 1,
                     implementer_agent_id = ?1, lease_expires_at = ?2 WHERE task_id = ?3",
                params![agent.agent_id, expires, tid],
            ).map_err(|e| QueueError::Db(e.to_string()))?;
        } else {
            tx.execute(
                "UPDATE tasks SET status = 'REVIEWING', fencing_token = fencing_token + 1,
                     reviewer_agent_id = ?1, lease_expires_at = ?2 WHERE task_id = ?3",
                params![agent.agent_id, expires, tid],
            ).map_err(|e| QueueError::Db(e.to_string()))?;
        }

        tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
        drop(conn);
        self.get_task(&tid).map(Some)
    }

    pub fn verify_write_lease(&self, task_id: &str, agent: &AgentProfile, fencing_token: i64) -> Result<(String, String, String), QueueError> {
        let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let row = conn.query_row(
            "SELECT status, fencing_token, implementer_agent_id, write_mode, file_path, slot_begin, slot_end
             FROM tasks WHERE task_id = ?1",
            params![task_id],
            |r| Ok((
                r.get::<_, String>(0)?, r.get::<_, i64>(1)?, r.get::<_, Option<String>>(2)?,
                r.get::<_, String>(3)?, r.get::<_, String>(4)?, r.get::<_, Option<String>>(5)?, r.get::<_, Option<String>>(6)?,
            )),
        ).map_err(|_| QueueError::NotFound(format!("task '{}' not found", task_id)))?;
        if row.0 != "IN_PROGRESS" {
            return Err(QueueError::InvalidTransition("task is not IN_PROGRESS".into()));
        }
        if row.1 != fencing_token || row.2.as_deref() != Some(agent.agent_id.as_str()) {
            return Err(QueueError::StaleFencingToken("stale fencing token or agent mismatch".into()));
        }
        if row.3 != "shared_slot" {
            return Err(QueueError::InvalidTransition("write-slot is only for shared_slot tasks".into()));
        }
        Ok((row.4, row.5.unwrap_or_default(), row.6.unwrap_or_default()))
    }

    pub fn submit_implementation(
        &self,
        task_id: &str,
        agent: &AgentProfile,
        fencing_token: i64,
        head_sha: &str,
        remediation_mode: Option<&str>,
        notes: &str,
    ) -> Result<TaskView, QueueError> {
        if agent.assigned_role == "reviewer" {
            return Err(QueueError::RoleMismatch("ROLE_MISMATCH: reviewer-locked agent cannot submit implementation".into()));
        }
        let mut conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let tx = conn.transaction().map_err(|e| QueueError::Db(e.to_string()))?;
        let (status, cur_token, epoch, owner): (String, i64, i64, Option<String>) = tx
            .query_row(
                "SELECT status, fencing_token, epoch, implementer_agent_id FROM tasks WHERE task_id = ?1",
                params![task_id],
                |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
            )
            .map_err(|_| QueueError::NotFound(format!("task '{}' not found", task_id)))?;

        if status != "IN_PROGRESS" {
            return Err(QueueError::InvalidTransition(format!("expected IN_PROGRESS, got {}", status)));
        }
        if cur_token != fencing_token || owner.as_deref() != Some(agent.agent_id.as_str()) {
            return Err(QueueError::StaleFencingToken("fencing token or owner mismatch".into()));
        }

        let role = if epoch > 1 || remediation_mode.is_some() { "patcher" } else { "implementer" };
        let ts = now_ts();
        let sig = sha256_hex(&format!("{}:{}:{}:{}:{}:{}", task_id, epoch, role, agent.agent_id, fencing_token, ts), 16);

        tx.execute(
            "INSERT INTO sign_offs
             (task_id, epoch, role, agent_id, model_name, effort_level, remediation_mode, head_sha, fencing_token, timestamp, signature_hash, notes)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12)",
            params![task_id, epoch, role, agent.agent_id, agent.model_name, agent.effort_level, remediation_mode, head_sha, fencing_token, ts, sig, notes],
        ).map_err(|e| QueueError::Db(e.to_string()))?;

        tx.execute(
            "UPDATE tasks SET status = 'IN_REVIEW', head_sha = ?1, lease_expires_at = NULL WHERE task_id = ?2",
            params![head_sha, task_id],
        ).map_err(|e| QueueError::Db(e.to_string()))?;

        tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
        drop(conn);
        self.get_task(task_id)
    }

    pub fn submit_review(
        &self,
        task_id: &str,
        agent: &AgentProfile,
        fencing_token: i64,
        council_seat: Option<&str>,
        verdict: &str,
        notes: &str,
    ) -> Result<TaskView, QueueError> {
        if agent.assigned_role != "reviewer" {
            return Err(QueueError::RoleMismatch("ROLE_MISMATCH: only reviewer-locked agents may submit reviews".into()));
        }
        let mut conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let tx = conn.transaction().map_err(|e| QueueError::Db(e.to_string()))?;
        let (status, cur_token, epoch, req_rev, impl_id, rev_id): (String, i64, i64, i64, Option<String>, Option<String>) = tx
            .query_row(
                "SELECT status, fencing_token, epoch, required_reviewers, implementer_agent_id, reviewer_agent_id
                 FROM tasks WHERE task_id = ?1",
                params![task_id],
                |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?, r.get(4)?, r.get(5)?)),
            )
            .map_err(|_| QueueError::NotFound(format!("task '{}' not found", task_id)))?;

        let authored_count: i64 = tx.query_row(
            "SELECT COUNT(*) FROM sign_offs WHERE task_id = ?1 AND agent_id = ?2 AND role IN ('implementer', 'patcher')",
            params![task_id, agent.agent_id],
            |r| r.get(0),
        ).unwrap_or(0);
        if impl_id.as_deref() == Some(agent.agent_id.as_str()) || authored_count > 0 {
            return Err(QueueError::SelfReviewForbidden(format!(
                "SELF_REVIEW_FORBIDDEN: '{}' ({}) authored or patched task '{}'",
                agent.agent_id, agent.model_name, task_id
            )));
        }

        if status != "REVIEWING" {
            return Err(QueueError::InvalidTransition(format!("expected REVIEWING, got {}", status)));
        }
        if cur_token != fencing_token || rev_id.as_deref() != Some(agent.agent_id.as_str()) {
            return Err(QueueError::StaleFencingToken("reviewer fencing token or owner mismatch".into()));
        }

        let ts = now_ts();
        let sig = sha256_hex(&format!("{}:{}:reviewer:{}:{}:{}", task_id, epoch, agent.agent_id, fencing_token, ts), 16);
        tx.execute(
            "INSERT INTO sign_offs
             (task_id, epoch, role, agent_id, model_name, effort_level, council_seat, verdict, fencing_token, timestamp, signature_hash, notes)
             VALUES (?1, ?2, 'reviewer', ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11)",
            params![task_id, epoch, agent.agent_id, agent.model_name, agent.effort_level, council_seat, verdict, fencing_token, ts, sig, notes],
        ).map_err(|e| QueueError::Db(e.to_string()))?;

        if verdict.eq_ignore_ascii_case("APPROVE") {
            let approved_distinct: i64 = tx.query_row(
                "SELECT COUNT(DISTINCT agent_id) FROM sign_offs
                 WHERE task_id = ?1 AND epoch = ?2 AND role = 'reviewer' AND UPPER(verdict) = 'APPROVE'",
                params![task_id, epoch],
                |r| r.get(0),
            ).map_err(|e| QueueError::Db(e.to_string()))?;
            if approved_distinct >= req_rev {
                tx.execute("UPDATE tasks SET status = 'AI_APPROVED', lease_expires_at = NULL WHERE task_id = ?1", params![task_id])
                    .map_err(|e| QueueError::Db(e.to_string()))?;
                tx.execute(
                    "UPDATE tasks SET status = 'READY'
                     WHERE status = 'PENDING'
                       AND NOT EXISTS (
                           SELECT 1 FROM task_dependencies d
                           JOIN tasks dep ON dep.task_id = d.depends_on
                           WHERE d.task_id = tasks.task_id AND dep.status NOT IN ('AI_APPROVED', 'MERGED')
                       )",
                    [],
                ).map_err(|e| QueueError::Db(e.to_string()))?;
            } else {
                tx.execute("UPDATE tasks SET status = 'IN_REVIEW', reviewer_agent_id = NULL, lease_expires_at = NULL WHERE task_id = ?1", params![task_id])
                    .map_err(|e| QueueError::Db(e.to_string()))?;
            }
        } else {
            tx.execute("UPDATE tasks SET status = 'READY', epoch = epoch + 1, reviewer_agent_id = NULL, lease_expires_at = NULL WHERE task_id = ?1", params![task_id])
                .map_err(|e| QueueError::Db(e.to_string()))?;
        }

        tx.commit().map_err(|e| QueueError::Db(e.to_string()))?;
        drop(conn);
        self.get_task(task_id)
    }

    pub fn get_task(&self, task_id: &str) -> Result<TaskView, QueueError> {
        let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
        let mut task = conn.query_row(
            "SELECT task_id, tier, title, write_mode, file_path, slot_begin, slot_end,
                    status, epoch, fencing_token, required_reviewers, implementer_agent_id, reviewer_agent_id, head_sha
             FROM tasks WHERE task_id = ?1",
            params![task_id],
            |r| Ok(TaskView {
                task_id: r.get(0)?, tier: r.get(1)?, title: r.get(2)?, write_mode: r.get(3)?,
                file_path: r.get(4)?, slot_begin: r.get(5)?, slot_end: r.get(6)?, status: r.get(7)?,
                epoch: r.get(8)?, fencing_token: r.get(9)?, required_reviewers: r.get(10)?,
                implementer_agent_id: r.get(11)?, reviewer_agent_id: r.get(12)?, head_sha: r.get(13)?,
                sign_offs: Vec::new(),
            }),
        ).map_err(|_| QueueError::NotFound(format!("task '{}' not found", task_id)))?;

        let mut stmt = conn.prepare(
            "SELECT id, task_id, epoch, role, agent_id, model_name, effort_level, council_seat, verdict,
                    remediation_mode, head_sha, fencing_token, timestamp, signature_hash, notes
             FROM sign_offs WHERE task_id = ?1 ORDER BY id ASC"
        ).map_err(|e| QueueError::Db(e.to_string()))?;
        let rows = stmt.query_map(params![task_id], |r| Ok(SignOffRecord {
            id: r.get(0)?, task_id: r.get(1)?, epoch: r.get(2)?, role: r.get(3)?,
            agent_id: r.get(4)?, model_name: r.get(5)?, effort_level: r.get(6)?,
            council_seat: r.get(7)?, verdict: r.get(8)?, remediation_mode: r.get(9)?,
            head_sha: r.get(10)?, fencing_token: r.get(11)?, timestamp: r.get(12)?,
            signature_hash: r.get(13)?, notes: r.get(14)?,
        })).map_err(|e| QueueError::Db(e.to_string()))?;
        for r in rows {
            task.sign_offs.push(r.map_err(|e| QueueError::Db(e.to_string()))?);
        }
        Ok(task)
    }

    pub fn list_tasks(&self) -> Result<Vec<TaskView>, QueueError> {
        let ids: Vec<String> = {
            let conn = self.conn.lock().map_err(|_| QueueError::Db("mutex poisoned".into()))?;
            let mut stmt = conn.prepare("SELECT task_id FROM tasks ORDER BY priority DESC, task_id ASC")
                .map_err(|e| QueueError::Db(e.to_string()))?;
            let rows = stmt.query_map([], |r| r.get(0)).map_err(|e| QueueError::Db(e.to_string()))?;
            rows.filter_map(Result::ok).collect()
        };
        ids.into_iter().map(|id| self.get_task(&id)).collect()
    }
}
