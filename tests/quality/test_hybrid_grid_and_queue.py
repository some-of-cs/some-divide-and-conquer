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
            "node_id": "slot-1.2.3.1.1",
            "tier": "L5",
            "parent_node_id": "unit-1.2.3.1",
            "title": "verify_webhook_hmac",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/slot_1_2_3_1_1.rs",
            "depends_on": ["pat-hmac-01"],
            "required_reviewers": 2,
            "validation_layers": {
                "l1_input_schema": "Reject non-hex signature strings",
                "l3_security_boundaries": "Use PAT-HMAC-01 constant_time_eq",
            },
            "critical_scenarios": [
                {"id": "SC-01", "category": "happy", "given": "Valid SHA-512 hex", "when": "verify_webhook_hmac()", "expected_then": "Ok(())", "golden_vector": "paymob_v1"},
                {"id": "SC-02", "category": "security", "given": "Forged last byte", "when": "verify_webhook_hmac()", "expected_then": "Err(SignatureMismatch)", "golden_vector": "paymob_bad_v1"},
            ],
        },
        {
            "node_id": "slot-1.2.3.1.2",
            "tier": "L5",
            "parent_node_id": "unit-1.2.3.1",
            "title": "canonicalize_paymob_payload",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/slot_1_2_3_1_2.rs",
            "depends_on": ["slot-1.2.3.1.1"],
            "required_reviewers": 1,
        },
        {
            "node_id": "slot-enum-status",
            "tier": "L5",
            "parent_node_id": "unit-1.2.3.2",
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
    def test_materializes_mind_map_validation_layers_and_signoff_cards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mb.materialize(SAMPLE_BP, root)

            card = (root / ".agents/tasks/slot-1.2.3.1.1.md").read_text()
            self.assertIn("```mermaid", card)
            self.assertIn("Upstream: pat-hmac-01", card)
            self.assertIn("Downstream: slot-1.2.3.1.2", card)
            self.assertIn("Validation Layers & Critical Scenarios", card)
            self.assertIn("Use PAT-HMAC-01 constant_time_eq", card)
            self.assertIn("paymob_bad_v1", card)
            self.assertIn("Model / Effort", card)
            self.assertIn("`reviewer-2`", card)

            saved = json.loads((root / ".agents/dag/lane-manifest.json").read_text())
            t1 = next(t for t in saved["tasks"] if t["task_id"] == "slot-1.2.3.1.1")
            self.assertEqual(t1["used_by"], ["slot-1.2.3.1.2"])


if __name__ == "__main__":
    unittest.main()
