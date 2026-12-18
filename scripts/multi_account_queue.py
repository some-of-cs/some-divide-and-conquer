#!/usr/bin/env python3
"""Two-Plane Multi-Account Lease Queue (SQLite WAL + Kleppmann Fencing Tokens).

Allows multiple Gemini / cloud agent accounts to claim ready tasks from
`.agents/dag/task-graph.json` concurrently with zero collisions or quota loss:
  - SQLite WAL `BEGIN IMMEDIATE` atomic lease acquisition
  - Monotonic Kleppmann fencing tokens rejecting stale writes
  - `effect_ledger` idempotency guard for external side effects
  - `yield` zero-loss quota handoff (records WIP git ref, puts account in COOLDOWN,
    returns task to READY without exhausting max_attempts)
  - Automatic Kahn `in_degree` unblocking on task completion
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any

DEFAULT_LEASE_TTL_SEC = 300
DEFAULT_COOLDOWN_SEC = 900


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Path) -> None:
    conn = _connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                tier TEXT NOT NULL,
                role TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'polyglot',
                priority_score REAL NOT NULL DEFAULT 0.0,
                in_degree INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'PENDING',
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                claimed_by TEXT,
                fencing_token INTEGER NOT NULL DEFAULT 0,
                lease_expires_at REAL,
                wip_ref TEXT,
                payload_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS edges (
                src_task_id TEXT NOT NULL,
                dst_task_id TEXT NOT NULL,
                kind TEXT NOT NULL DEFAULT 'dependency',
                PRIMARY KEY (src_task_id, dst_task_id)
            );

            CREATE TABLE IF NOT EXISTS accounts (
                account_id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                cooldown_until REAL NOT NULL DEFAULT 0,
                tasks_completed INTEGER NOT NULL DEFAULT 0,
                yields_count INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS effect_ledger (
                idempotency_key TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                fencing_token INTEGER NOT NULL,
                effect_type TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            """
        )
    finally:
        conn.close()


def sync_dag(db_path: Path, dag_path: Path) -> dict[str, int]:
    init_db(db_path)
    dag = json.loads(dag_path.read_text(encoding="utf-8"))
    nodes: dict[str, Any] = dag.get("nodes", {})
    edges: list[dict[str, str]] = dag.get("edges", [])

    conn = _connect(db_path)
    inserted = 0
    updated = 0
    try:
        conn.execute("BEGIN IMMEDIATE")
        for tid, node in nodes.items():
            row = conn.execute("SELECT status FROM tasks WHERE task_id = ?", (tid,)).fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO tasks (task_id, tier, role, language, priority_score, in_degree, status, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        tid,
                        node.get("tier", "L5"),
                        node.get("role", "construct-implement"),
                        node.get("language", "polyglot"),
                        float(node.get("priority_score", 0.0)),
                        int(node.get("in_degree", 0)),
                        node.get("status", "PENDING"),
                        json.dumps(node),
                    ),
                )
                inserted += 1
            else:
                if row["status"] in ("PENDING", "READY"):
                    conn.execute(
                        """
                        UPDATE tasks
                        SET priority_score = ?, in_degree = ?, status = ?, payload_json = ?
                        WHERE task_id = ?
                        """,
                        (
                            float(node.get("priority_score", 0.0)),
                            int(node.get("in_degree", 0)),
                            node.get("status", row["status"]),
                            json.dumps(node),
                            tid,
                        ),
                    )
                    updated += 1

        conn.execute("DELETE FROM edges")
        for e in edges:
            conn.execute(
                "INSERT OR IGNORE INTO edges (src_task_id, dst_task_id, kind) VALUES (?, ?, ?)",
                (e["from"], e["to"], e.get("kind", "dependency")),
            )
        conn.execute("COMMIT")
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
    return {"inserted": inserted, "updated": updated, "edges": len(edges)}


def claim_task(
    db_path: Path,
    account_id: str,
    tier: str | None = None,
    ttl_sec: int = DEFAULT_LEASE_TTL_SEC,
) -> dict[str, Any] | None:
    now = time.time()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "INSERT OR IGNORE INTO accounts (account_id, status, cooldown_until) VALUES (?, 'ACTIVE', 0)",
            (account_id,),
        )
        acc = conn.execute("SELECT * FROM accounts WHERE account_id = ?", (account_id,)).fetchone()
        if acc["status"] == "COOLDOWN" and acc["cooldown_until"] > now:
            conn.execute("COMMIT")
            return {
                "claimed": False,
                "reason": "ACCOUNT_IN_COOLDOWN",
                "cooldown_remaining_sec": round(acc["cooldown_until"] - now, 1),
            }
        if acc["status"] == "COOLDOWN" and acc["cooldown_until"] <= now:
            conn.execute("UPDATE accounts SET status = 'ACTIVE', cooldown_until = 0 WHERE account_id = ?", (account_id,))

        conn.execute(
            """
            UPDATE tasks
            SET status = 'READY', claimed_by = NULL, lease_expires_at = NULL
            WHERE status = 'CLAIMED' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?
            """,
            (now,),
        )

        query = "SELECT * FROM tasks WHERE status = 'READY' AND attempts < max_attempts"
        params: list[Any] = []
        if tier:
            query += " AND tier = ?"
            params.append(tier)
        query += " ORDER BY priority_score DESC, task_id ASC LIMIT 1"

        row = conn.execute(query, params).fetchone()
        if row is None:
            conn.execute("COMMIT")
            return None

        new_token = int(row["fencing_token"]) + 1
        expires_at = now + ttl_sec
        conn.execute(
            """
            UPDATE tasks
            SET status = 'CLAIMED',
                claimed_by = ?,
                fencing_token = ?,
                lease_expires_at = ?,
                attempts = attempts + 1
            WHERE task_id = ?
            """,
            (account_id, new_token, expires_at, row["task_id"]),
        )
        conn.execute("COMMIT")
        return {
            "claimed": True,
            "task_id": row["task_id"],
            "tier": row["tier"],
            "role": row["role"],
            "language": row["language"],
            "fencing_token": new_token,
            "lease_expires_at": expires_at,
            "wip_ref": row["wip_ref"],
            "payload": json.loads(row["payload_json"]),
        }
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def heartbeat_task(db_path: Path, task_id: str, fencing_token: int, ttl_sec: int = DEFAULT_LEASE_TTL_SEC) -> bool:
    now = time.time()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            """
            UPDATE tasks
            SET lease_expires_at = ?
            WHERE task_id = ? AND status = 'CLAIMED' AND fencing_token = ?
            """,
            (now + ttl_sec, task_id, fencing_token),
        )
        conn.execute("COMMIT")
        return cur.rowcount == 1
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def yield_task(
    db_path: Path,
    task_id: str,
    account_id: str,
    fencing_token: int,
    wip_ref: str,
    cooldown_sec: int = DEFAULT_COOLDOWN_SEC,
) -> dict[str, Any]:
    """Zero-loss quota handoff: saves WIP ref, puts account in COOLDOWN, returns task to READY without burning attempt."""
    now = time.time()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if not row or row["fencing_token"] != fencing_token or row["status"] != "CLAIMED":
            raise ValueError("Stale fencing_token or task is not currently CLAIMED.")

        conn.execute(
            """
            UPDATE tasks
            SET status = 'READY',
                claimed_by = NULL,
                lease_expires_at = NULL,
                wip_ref = ?,
                attempts = MAX(0, attempts - 1)
            WHERE task_id = ? AND fencing_token = ?
            """,
            (wip_ref, task_id, fencing_token),
        )
        conn.execute(
            """
            INSERT INTO accounts (account_id, status, cooldown_until, yields_count)
            VALUES (?, 'COOLDOWN', ?, 1)
            ON CONFLICT(account_id) DO UPDATE SET
                status = 'COOLDOWN',
                cooldown_until = excluded.cooldown_until,
                yields_count = yields_count + 1
            """,
            (account_id, now + cooldown_sec),
        )
        conn.execute("COMMIT")
        return {
            "yielded": True,
            "task_id": task_id,
            "account_id": account_id,
            "wip_ref": wip_ref,
            "cooldown_until": now + cooldown_sec,
        }
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def complete_task(
    db_path: Path,
    task_id: str,
    fencing_token: int,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    now = time.time()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if not row:
            raise KeyError(f"Unknown task_id: {task_id}")
        if row["fencing_token"] != fencing_token:
            raise ValueError(
                f"Fencing token mismatch for {task_id}: expected {row['fencing_token']}, got {fencing_token}"
            )

        idem_key = idempotency_key or f"complete:{task_id}:{fencing_token}"
        existing = conn.execute(
            "SELECT idempotency_key FROM effect_ledger WHERE idempotency_key = ?", (idem_key,)
        ).fetchone()
        if existing:
            conn.execute("COMMIT")
            return {"completed": True, "idempotent_replay": True, "unblocked": []}

        conn.execute(
            "INSERT INTO effect_ledger (idempotency_key, task_id, fencing_token, effect_type, created_at) VALUES (?, ?, ?, 'COMPLETE', ?)",
            (idem_key, task_id, fencing_token, now),
        )
        conn.execute(
            "UPDATE tasks SET status = 'COMPLETED', lease_expires_at = NULL WHERE task_id = ?",
            (task_id,),
        )
        if row["claimed_by"]:
            conn.execute(
                "UPDATE accounts SET tasks_completed = tasks_completed + 1 WHERE account_id = ?",
                (row["claimed_by"],),
            )

        downstream = conn.execute(
            "SELECT dst_task_id FROM edges WHERE src_task_id = ?", (task_id,)
        ).fetchall()
        unblocked: list[str] = []
        for d in downstream:
            dst = d["dst_task_id"]
            conn.execute(
                "UPDATE tasks SET in_degree = MAX(0, in_degree - 1) WHERE task_id = ?", (dst,)
            )
            dst_row = conn.execute("SELECT status, in_degree FROM tasks WHERE task_id = ?", (dst,)).fetchone()
            if dst_row and dst_row["status"] == "PENDING" and dst_row["in_degree"] == 0:
                conn.execute("UPDATE tasks SET status = 'READY' WHERE task_id = ?", (dst,))
                unblocked.append(dst)

        conn.execute("COMMIT")
        return {"completed": True, "idempotent_replay": False, "unblocked": unblocked}
    except Exception:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def queue_status(db_path: Path) -> dict[str, Any]:
    conn = _connect(db_path)
    try:
        counts = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM tasks GROUP BY status").fetchall()
        }
        accounts = [dict(r) for r in conn.execute("SELECT * FROM accounts ORDER BY account_id").fetchall()]
        return {"task_counts": counts, "accounts": accounts}
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Account SQLite WAL Lease Queue")
    parser.add_argument("--db", type=Path, default=Path(".agents/dag/queue.sqlite"))
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")

    p_sync = sub.add_parser("sync-dag")
    p_sync.add_argument("--graph", type=Path, required=True)

    p_claim = sub.add_parser("claim")
    p_claim.add_argument("--account", type=str, required=True)
    p_claim.add_argument("--tier", type=str, default=None)
    p_claim.add_argument("--ttl", type=int, default=DEFAULT_LEASE_TTL_SEC)

    p_hb = sub.add_parser("heartbeat")
    p_hb.add_argument("--task-id", type=str, required=True)
    p_hb.add_argument("--token", type=int, required=True)

    p_yield = sub.add_parser("yield")
    p_yield.add_argument("--task-id", type=str, required=True)
    p_yield.add_argument("--account", type=str, required=True)
    p_yield.add_argument("--token", type=int, required=True)
    p_yield.add_argument("--wip-ref", type=str, required=True)
    p_yield.add_argument("--cooldown", type=int, default=DEFAULT_COOLDOWN_SEC)

    p_comp = sub.add_parser("complete")
    p_comp.add_argument("--task-id", type=str, required=True)
    p_comp.add_argument("--token", type=int, required=True)
    p_comp.add_argument("--idempotency-key", type=str, default=None)

    sub.add_parser("status")

    args = parser.parse_args()
    if args.cmd == "init":
        init_db(args.db)
        print(json.dumps({"ok": True, "db": str(args.db)}))
        return 0
    if args.cmd == "sync-dag":
        print(json.dumps(sync_dag(args.db, args.graph), indent=2))
        return 0
    if args.cmd == "claim":
        print(json.dumps(claim_task(args.db, args.account, args.tier, args.ttl), indent=2))
        return 0
    if args.cmd == "heartbeat":
        print(json.dumps({"ok": heartbeat_task(args.db, args.task_id, args.token)}))
        return 0
    if args.cmd == "yield":
        print(json.dumps(yield_task(args.db, args.task_id, args.account, args.token, args.wip_ref, args.cooldown), indent=2))
        return 0
    if args.cmd == "complete":
        print(json.dumps(complete_task(args.db, args.task_id, args.token, args.idempotency_key), indent=2))
        return 0
    if args.cmd == "status":
        print(json.dumps(queue_status(args.db), indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
