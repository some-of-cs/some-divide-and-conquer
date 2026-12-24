import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import dac_router


class TestUniversalDacRouter(unittest.TestCase):
    def test_detects_non_dac_brownfield_and_routes_to_adopt(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "Cargo.toml").write_text('[package]\nname = "demo"\n')
            (repo / "src").mkdir()
            (repo / "src/lib.rs").write_text("pub fn ok() -> bool { true }\n")
            report = dac_router.detect_repo_status(repo)
            self.assertEqual(report["mode"], "NON-DAC")
            self.assertEqual(report["brownfield"]["languages"], ["Rust"])
            self.assertEqual(report["next_command"], "/dac:adopt")
            self.assertTrue(len(report["v2_gaps"]) >= 3)

    def test_detects_dac_v1_legacy_and_routes_to_adopt_then_tasks(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            cp = repo / ".agents/checkpoints/module-1"
            cp.mkdir(parents=True)
            (cp / "checkpoint.json").write_text(json.dumps({"status": "merged"}))
            report = dac_router.detect_repo_status(repo)
            self.assertEqual(report["mode"], "DAC-v1")
            self.assertEqual(report["v1_checkpoints_count"], 1)
            self.assertEqual(report["next_command"], "/dac:adopt")

            (repo / "docs").mkdir(exist_ok=True)
            (repo / "docs/V2_ADOPTION_ROADMAP.md").write_text("# Roadmap\n")
            report2 = dac_router.detect_repo_status(repo)
            self.assertEqual(report2["next_command"], "/dac:tasks")

    def test_detects_dac_v2_and_routes_through_materialize_queue_run(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            v2 = repo / ".agents/v2"
            v2.mkdir(parents=True)
            (v2 / "blueprint-tasks.json").write_text("[]")
            self.assertEqual(dac_router.detect_repo_status(repo)["next_command"], "/dac:materialize")

            (v2 / "lane-manifest.json").write_text("{}")
            self.assertEqual(dac_router.detect_repo_status(repo)["next_command"], "/dac:queue")

            conn = sqlite3.connect(str(v2 / "queue.sqlite"))
            conn.execute("CREATE TABLE tasks (id TEXT, state TEXT)")
            conn.execute("CREATE TABLE agents (agent_id TEXT, role TEXT, model_name TEXT, effort_level TEXT)")
            conn.execute("INSERT INTO tasks VALUES ('t1', 'PENDING')")
            conn.commit()
            conn.close()

            report = dac_router.detect_repo_status(repo)
            self.assertEqual(report["mode"], "DAC-v2")
            self.assertEqual(report["next_command"], "/dac:run")
            self.assertEqual(report["queue"]["tasks_by_state"]["PENDING"], 1)


if __name__ == "__main__":
    unittest.main()
