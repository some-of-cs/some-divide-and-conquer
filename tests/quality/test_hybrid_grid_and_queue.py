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
        },
        {
            "node_id": "slot-1.2.3.1.2",
            "tier": "L5",
            "parent_node_id": "unit-1.2.3.1",
            "title": "canonicalize_paymob_payload",
            "language": "rust",
            "write_mode": "dedicated_file",
            "file_path": "crates/paymob-webhook/src/slots/slot_1_2_3_1_2.rs",
            "depends_on": [],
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
    def test_materializes_dedicated_shared_barrels_and_signoff_cards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            mb.materialize(SAMPLE_BP, root)

            f1 = root / "crates/paymob-webhook/src/slots/slot_1_2_3_1_1.rs"
            f2 = root / "crates/paymob-webhook/src/slots/slot_1_2_3_1_2.rs"
            barrel = root / "crates/paymob-webhook/src/slots/mod.rs"
            self.assertTrue(f1.exists() and f2.exists() and barrel.exists())
            self.assertIn("pub mod slot_1_2_3_1_1;", barrel.read_text())

            shared = root / "crates/paymob-webhook/src/shared_types.rs"
            stxt = shared.read_text()
            self.assertIn("// @slot:begin slot-enum-status", stxt)
            self.assertIn("// @slot:end slot-enum-status", stxt)

            card = root / ".agents/tasks/slot-1.2.3.1.1.md"
            ctxt = card.read_text()
            self.assertIn("Implementer Sign-Off", ctxt)
            self.assertIn("Independent Reviewer Sign-Offs (1..N)", ctxt)
            self.assertIn("`reviewer-2`", ctxt)
            self.assertIn("Patcher / Batcher Sign-Offs (0..M)", ctxt)

            f1.write_text("pub fn verify_webhook_hmac() -> bool { true }\n")
            manifest2 = mb.materialize(SAMPLE_BP, root)
            self.assertIn("crates/paymob-webhook/src/slots/slot_1_2_3_1_1.rs", manifest2["summary"]["skipped_files"])
            self.assertIn("true", f1.read_text())

            saved = json.loads((root / ".agents/dag/lane-manifest.json").read_text())
            self.assertEqual(saved["write_isolation"], "hybrid_c")
            self.assertEqual(len(saved["tasks"]), 3)


if __name__ == "__main__":
    unittest.main()
