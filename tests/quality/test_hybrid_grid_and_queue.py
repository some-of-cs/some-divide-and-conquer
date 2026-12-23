import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import materialize_blueprint as mb

SAMPLE_BP = {
    "project": "some-payment-adapter",
    "directories": ["crates/paymob-webhook/src/slots"],
    "tasks": [
        {
            "node_id": "unit-1.2.3.1",
            "tier": "L4",
            "title": "authenticate_webhook_unit",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/unit_1_2_3_1.rs",
            "depends_on": ["slot-1.2.3.1.1", "slot-1.2.3.1.2"],
            "required_reviewers": 2,
        },
        {
            "node_id": "slot-1.2.3.1.2",
            "tier": "L5",
            "title": "canonicalize_paymob_payload",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/slot_1_2_3_1_2.rs",
            "depends_on": ["slot-1.2.3.1.1"],
            "required_reviewers": 1,
        },
        {
            "node_id": "slot-1.2.3.1.1",
            "tier": "L5",
            "title": "verify_webhook_hmac",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/slot_1_2_3_1_1.rs",
            "depends_on": [],
            "required_reviewers": 2,
        },
        {
            "node_id": "slot-enum-status",
            "tier": "L5",
            "title": "PaymentState variants",
            "language": "rust",
            "write_mode": "shared_slot",
            "file_path": "crates/paymob-webhook/src/shared_types.rs",
            "depends_on": [],
            "required_reviewers": 2,
        },
    ],
}


class HybridGridMaterializerTests(unittest.TestCase):
    def test_unblocked_first_ordering_and_blocked_by_mind_map(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = mb.materialize(SAMPLE_BP, root)
            order = [t["task_id"] for t in manifest["tasks"]]

            self.assertEqual(order[0], "slot-1.2.3.1.1")
            self.assertEqual(order[1], "slot-enum-status")
            self.assertEqual(order[2], "slot-1.2.3.1.2")
            self.assertEqual(order[3], "unit-1.2.3.1")

            blocked_card = (root / ".agents/tasks/unit-1.2.3.1.md").read_text()
            self.assertIn("BLOCKED (Wave 2) — DO NOT START", blocked_card)
            self.assertIn("BLOCKED BY (must finish first)", blocked_card)

            ready_card = (root / ".agents/tasks/slot-1.2.3.1.1.md").read_text()
            self.assertIn("READY NOW (Wave 0 — Zero Blockers)", ready_card)
            self.assertIn("UNBLOCKS", ready_card)

    def test_detects_dependency_cycle(self):
        cyclic_bp = {
            "project": "bad",
            "tasks": [
                {"node_id": "a", "file_path": "a.rs", "depends_on": ["b"]},
                {"node_id": "b", "file_path": "b.rs", "depends_on": ["a"]},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                mb.materialize(cyclic_bp, Path(td))


if __name__ == "__main__":
    unittest.main()
