#!/usr/bin/env python3
"""End-to-end unit & integration tests for SDAC v2.1.0 polyglot pipeline."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "quality"))

import build_review_site  # noqa: E402
import multi_account_queue  # noqa: E402
import process_review_decisions  # noqa: E402
import render_pr_body  # noqa: E402
import skeleton_verifier  # noqa: E402
import task_dag_compiler  # noqa: E402


SAMPLE_BLUEPRINT = {
    "project": "payments",
    "slice_id": "S1",
    "constructs": [
        {
            "slot_id": "slot-1.2.3.1.1",
            "module_id": "M2",
            "story_id": "US3",
            "unit_id": "U1",
            "language": "kotlin",
            "construct_kind": "sealed",
            "dmn_construct_rule": "DMN-C04",
            "symbol": "AuthError",
            "signature": "sealed interface AuthError",
            "file_path": "src/auth/AuthError.kt",
            "branch": "feat/s1-m2-us3-u1-sealed-auth-error",
            "parent_branch": "feat/s1-m2-us3-u1",
            "head_sha": "abc12345",
            "ai_review": {
                "implementer_agent_id": "impl-subagent-1",
                "reviewer_agent_id": "reviewer-subagent-2",
                "verdict": "APPROVED",
                "cycles_completed": 2,
            },
            "is_root_contract": True,
            "depends_on": [],
            "unblocks": ["slot-1.2.3.4.1", "slot-1.2.3.4.2"],
            "loc_changed": 24,
            "cogc": 2,
            "scope": "auth",
            "summary": "define sealed auth error hierarchy",
            "behavior": {
                "responsibility": "Represent all authentication failure states exhaustively.",
                "operations": ["Expose InvalidSignature and ExpiredToken variants."],
            },
            "diff": "+sealed interface AuthError {\n+  data object InvalidSignature : AuthError\n+}",
        },
        {
            "slot_id": "slot-1.2.3.4.1",
            "module_id": "M2",
            "story_id": "US3",
            "unit_id": "U4",
            "language": "swift",
            "construct_kind": "fn",
            "dmn_construct_rule": "DMN-C01",
            "symbol": "validateToken",
            "signature": "func validateToken(_ jwt: String) throws -> TokenClaims",
            "file_path": "Sources/Auth/TokenVerifier.swift",
            "branch": "feat/s1-m2-us3-u4-fn-validate-token",
            "parent_branch": "feat/s1-m2-us3-u4",
            "head_sha": "def67890",
            "is_root_contract": False,
            "depends_on": ["slot-1.2.3.1.1"],
            "unblocks": ["slot-1.2.3.4.2"],
            "security_sensitive": True,
            "loc_changed": 42,
            "cogc": 7,
            "scope": "auth",
            "summary": "verify JWT signature and expiry window",
            "behavior": {
                "responsibility": "Verify JWT signature and reject expired tokens.",
                "operations": ["Check signature", "Check exp + drift"],
            },
            "diff": "+func validateToken(_ jwt: String) throws -> TokenClaims { }",
        },
        {
            "slot_id": "slot-1.2.3.4.2",
            "module_id": "M2",
            "story_id": "US3",
            "unit_id": "U4",
            "language": "rust",
            "construct_kind": "fn",
            "dmn_construct_rule": "DMN-C01",
            "symbol": "issue_session",
            "signature": "pub fn issue_session(claims: &TokenClaims) -> Result<Session, AuthError>",
            "file_path": "src/auth/session.rs",
            "branch": "feat/s1-m2-us3-u4-fn-issue-session",
            "parent_branch": "feat/s1-m2-us3-u4",
            "head_sha": "99988877",
            "is_root_contract": False,
            "depends_on": ["slot-1.2.3.1.1", "slot-1.2.3.4.1"],
            "unblocks": [],
            "loc_changed": 30,
            "cogc": 4,
            "scope": "auth",
            "summary": "issue signed session from validated claims",
            "diff": "+pub fn issue_session(claims: &TokenClaims) -> Result<Session, AuthError> { todo!() }",
        },
    ],
}


class TestV210Pipeline(unittest.TestCase):
    def test_polyglot_skeleton_verifier_kotlin_swift_rust(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "auth").mkdir(parents=True)
            (root / "Sources" / "Auth").mkdir(parents=True)
            (root / "contracts").mkdir(parents=True)

            (root / "src" / "auth" / "AuthError.kt").write_text(
                'fun initError() = TODO("slot:slot-1.2.3.1.1")\n', encoding="utf-8"
            )
            (root / "Sources" / "Auth" / "TokenVerifier.swift").write_text(
                'func validateToken() { fatalError("slot:slot-1.2.3.4.1") }\n', encoding="utf-8"
            )
            (root / "src" / "auth" / "session.rs").write_text(
                'pub fn issue_session() { todo!("slot:slot-1.2.3.4.2") }\n', encoding="utf-8"
            )

            for c in SAMPLE_BLUEPRINT["constructs"]:
                (root / "contracts" / f"{c['slot_id']}.json").write_text(
                    json.dumps(c), encoding="utf-8"
                )

            report = skeleton_verifier.verify_skeleton(
                root, root / "contracts", REPO_ROOT / "schemas" / "language-adapters.json"
            )
            self.assertTrue(report["passed"], report)
            self.assertEqual(report["active_languages"], ["kotlin", "rust", "swift"])
            self.assertEqual(report["planned_slots"], 3)

    def test_task_dag_compile_pipelining_and_patch_injection(self) -> None:
        dag = task_dag_compiler.compile_blueprint(SAMPLE_BLUEPRINT)
        self.assertIn("slot-1.2.3.1.1::sig", dag["nodes"])
        self.assertEqual(dag["nodes"]["slot-1.2.3.1.1::sig"]["status"], "READY")
        self.assertEqual(dag["nodes"]["slot-1.2.3.4.1::impl"]["status"], "PENDING")

        patched = task_dag_compiler.expand_patch(
            dag, "slot-1.2.3.4.1::review", reason="Handle 30s clock skew", mode="clean-regen"
        )
        self.assertIn("slot-1.2.3.4.1::review::patch#e2", patched["nodes"])
        self.assertIn("slot-1.2.3.4.1::review#e2", patched["nodes"])
        self.assertEqual(patched["nodes"]["slot-1.2.3.4.1::review"]["status"], "REJECTED")
        self.assertEqual(patched["nodes"]["slot-1.2.3.4.1::review::patch#e2"]["status"], "READY")

    def test_multi_account_queue_claim_yield_fencing_and_complete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dag_path = root / "task-graph.json"
            db_path = root / "queue.sqlite"
            dag = task_dag_compiler.compile_blueprint(SAMPLE_BLUEPRINT)
            dag_path.write_text(json.dumps(dag), encoding="utf-8")

            multi_account_queue.sync_dag(db_path, dag_path)
            c1 = multi_account_queue.claim_task(db_path, "gemini-acct-1")
            self.assertIsNotNone(c1)
            self.assertEqual(c1["task_id"], "slot-1.2.3.1.1::sig")
            token1 = c1["fencing_token"]

            y = multi_account_queue.yield_task(
                db_path, c1["task_id"], "gemini-acct-1", token1, "refs/wip/slot-1.2.3.1.1", cooldown_sec=60
            )
            self.assertTrue(y["yielded"])

            blocked = multi_account_queue.claim_task(db_path, "gemini-acct-1")
            self.assertEqual(blocked["reason"], "ACCOUNT_IN_COOLDOWN")

            c2 = multi_account_queue.claim_task(db_path, "gemini-acct-2")
            self.assertEqual(c2["task_id"], "slot-1.2.3.1.1::sig")
            self.assertEqual(c2["wip_ref"], "refs/wip/slot-1.2.3.1.1")
            self.assertGreater(c2["fencing_token"], token1)

            with self.assertRaises(ValueError):
                multi_account_queue.complete_task(db_path, c1["task_id"], token1)

            comp = multi_account_queue.complete_task(db_path, c2["task_id"], c2["fencing_token"])
            self.assertTrue(comp["completed"])
            self.assertIn("slot-1.2.3.1.1::impl", comp["unblocked"])

    def test_pr_naming_and_body_renderer(self) -> None:
        meta = {
            "project": "payments",
            "slice_id": "S1",
            "module_id": "M2",
            "story_id": "US3",
            "unit_id": "U4",
            "construct_kind": "fn",
            "symbol": "validateToken",
            "tier": "L5",
            "language": "kotlin",
            "scope": "auth",
            "summary": "verify JWT signature and expiry window",
            "branch": "feat/s1-m2-us3-u4-fn-validate-token",
            "parent_branch": "feat/s1-m2-us3-u4",
            "epoch": 2,
            "rejection_history": [{"epoch": 1, "reviewer": "Human", "reason": "Allow 30s drift"}],
        }
        title = render_pr_body.render_pr_title(meta)
        self.assertEqual(
            title, "[payments/S1/M2/US3/U4/fn:validateToken#e2] fix(auth): verify JWT signature and expiry window"
        )
        self.assertTrue(render_pr_body.lint_title(title)["valid"])
        self.assertFalse(render_pr_body.lint_title("Update auth.kt")["valid"])
        body = render_pr_body.render_pr_markdown(meta)
        self.assertIn("## 1. Fractal Lineage & Promotion Path", body)
        self.assertIn("## 7. Rejection & Regeneration History", body)

    def test_zero_ai_review_site_compiler_and_decision_processor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bp_path = root / "blueprint.json"
            bp_path.write_text(json.dumps(SAMPLE_BLUEPRINT), encoding="utf-8")
            site_dir = root / "portal"
            bundle = build_review_site.compile_site(
                bp_path, REPO_ROOT / "templates" / "blueprint-review-portal", site_dir
            )
            self.assertTrue((site_dir / "index.html").exists())
            self.assertTrue((site_dir / "blueprint-bundle.json").exists())
            self.assertEqual(bundle["roadmap"][0]["node_id"], "slot-1.2.3.1.1")
            self.assertIn("ROOT CONTRACT", bundle["roadmap"][0]["badges"])
            self.assertIn("AI APPROVED", bundle["roadmap"][0]["badges"])

            dag_path = root / "task-graph.json"
            dag = task_dag_compiler.compile_blueprint(SAMPLE_BLUEPRINT)
            dag_path.write_text(json.dumps(dag), encoding="utf-8")

            decisions_path = root / "decisions-queue.jsonl"
            decisions_path.write_text(
                json.dumps(
                    {
                        "node_id": "slot-1.2.3.1.1",
                        "task_id": "slot-1.2.3.1.1::review",
                        "branch": "feat/s1-m2-us3-u1-sealed-auth-error",
                        "parent_branch": "feat/s1-m2-us3-u1",
                        "head_sha": "abc12345",
                        "ai_review": {
                            "implementer_agent_id": "impl-subagent-1",
                            "reviewer_agent_id": "reviewer-subagent-2",
                            "verdict": "APPROVED",
                        },
                        "action": "approve",
                    }
                )
                + "\n"
                + json.dumps(
                    {
                        "node_id": "slot-1.2.3.4.1",
                        "task_id": "slot-1.2.3.4.1::review",
                        "branch": "feat/s1-m2-us3-u4-fn-validate-token",
                        "parent_branch": "feat/s1-m2-us3-u4",
                        "head_sha": "def67890",
                        "action": "reject",
                        "mode": "clean-regen",
                        "reason": "Missing clock skew tolerance",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            out = process_review_decisions.process_decisions(
                decisions_path, dag_path, root / "feedback.json", dry_run=True
            )
            self.assertEqual(out["processed"], 2)
            self.assertEqual(out["results"][0]["status"], "MERGED_DRY_RUN")
            self.assertEqual(out["results"][1]["status"], "PATCH_INJECTED")

            # Verify self-review (same agent implementing and judging) is hard-blocked
            bad_dec = root / "bad-decisions.jsonl"
            bad_dec.write_text(
                json.dumps(
                    {
                        "node_id": "slot-1.2.3.1.1",
                        "task_id": "slot-1.2.3.1.1::review",
                        "branch": "feat/s1-m2-us3-u1-sealed-auth-error",
                        "parent_branch": "feat/s1-m2-us3-u1",
                        "head_sha": "abc12345",
                        "ai_review": {
                            "implementer_agent_id": "agent-A",
                            "reviewer_agent_id": "agent-A",
                            "verdict": "APPROVED",
                        },
                        "action": "approve",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            blocked = process_review_decisions.process_decisions(
                bad_dec, dag_path, root / "feedback2.json", dry_run=True
            )
            self.assertEqual(blocked["results"][0]["status"], "BLOCKED_SELF_REVIEW_VIOLATION")


if __name__ == "__main__":
    unittest.main()
