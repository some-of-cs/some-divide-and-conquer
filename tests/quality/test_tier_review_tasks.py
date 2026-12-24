import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import materialize_blueprint as mb


class TestMultiTierSlicedReviewTasks(unittest.TestCase):
    def test_auto_wires_parallel_domain_sliced_reviews_across_l4_to_l0(self):
        blueprint = {
            "project": "gpu-engine",
            "auto_tier_reviews": True,
            "review_slices": [
                {"slug": "design", "label": "Design & Spec Conformance"},
                {"slug": "gpu-programming", "label": "GPU Programming Code Only"},
                {"slug": "linking-folder-arch", "label": "Linking & Folder Architecture"},
            ],
            "tasks": [
                {
                    "node_id": "fn-kernel-alloc",
                    "tier": "L5",
                    "unit_id": "u1",
                    "story_id": "us-1",
                    "module_id": "mod-gpu",
                    "slice_id": "slice-1",
                    "file_path": "src/gpu/alloc.rs",
                    "language": "rust",
                },
                {
                    "node_id": "fn-kernel-dispatch",
                    "tier": "L5",
                    "unit_id": "u1",
                    "story_id": "us-1",
                    "module_id": "mod-gpu",
                    "slice_id": "slice-1",
                    "file_path": "src/gpu/dispatch.rs",
                    "language": "rust",
                    "depends_on": ["fn-kernel-alloc"],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            manifest = mb.materialize(blueprint, repo)
            by_id = {t["task_id"]: t for t in manifest["tasks"]}

            self.assertEqual(by_id["fn-kernel-alloc"]["wave"], 0)
            self.assertEqual(by_id["fn-kernel-dispatch"]["wave"], 1)
            self.assertEqual(by_id["review-unit-u1"]["wave"], 2)

            for slug in ("design", "gpu-programming", "linking-folder-arch"):
                self.assertEqual(by_id[f"review-story-us-1--{slug}"]["wave"], 3)
                self.assertEqual(by_id[f"review-story-us-1--{slug}"]["review_slice"], slug)
                self.assertEqual(by_id[f"review-module-mod-gpu--{slug}"]["wave"], 4)
                self.assertEqual(by_id[f"review-slice-slice-1--{slug}"]["wave"], 5)
                self.assertEqual(by_id[f"review-project-gpu_engine--{slug}"]["wave"], 6)

            self.assertEqual(manifest["summary"]["implement_tasks"], 2)
            self.assertEqual(manifest["summary"]["tier_review_tasks"], 13)

            gpu_card = (repo / ".agents/tasks/review-module-mod-gpu--gpu-programming.md").read_text(encoding="utf-8")
            self.assertIn("BLOCKED (Wave 4)", gpu_card)
            self.assertIn("BLOCKED BY (must finish first)", gpu_card)

            self.assertEqual(by_id["fn-kernel-alloc"]["target_branch"], "feat/slice-1/mod-gpu/us-1/u1")
            self.assertFalse(by_id["fn-kernel-alloc"]["requires_human_signoff"])
            self.assertEqual(by_id["review-unit-u1"]["source_branch"], "feat/slice-1/mod-gpu/us-1/u1")
            self.assertEqual(by_id["review-unit-u1"]["target_branch"], "feat/slice-1/mod-gpu/us-1")
            self.assertEqual(by_id["review-story-us-1--design"]["source_branch"], "feat/slice-1/mod-gpu/us-1")
            self.assertEqual(by_id["review-story-us-1--design"]["target_branch"], "feat/slice-1/mod-gpu")
            self.assertEqual(by_id["review-module-mod-gpu--gpu-programming"]["source_branch"], "feat/slice-1/mod-gpu")
            self.assertEqual(by_id["review-module-mod-gpu--gpu-programming"]["target_branch"], "feat/slice-1")
            self.assertFalse(by_id["review-module-mod-gpu--gpu-programming"]["requires_human_signoff"])
            self.assertEqual(by_id["review-slice-slice-1--design"]["source_branch"], "feat/slice-1")
            self.assertEqual(by_id["review-slice-slice-1--design"]["target_branch"], "main")
            self.assertTrue(by_id["review-slice-slice-1--design"]["requires_human_signoff"])
            self.assertEqual(by_id["review-project-gpu_engine--linking-folder-arch"]["target_branch"], "main")
            self.assertTrue(by_id["review-project-gpu_engine--linking-folder-arch"]["requires_human_signoff"])

    def test_requires_spec_defined_review_slices_from_decomposition(self):
        blueprint = {
            "project": "payment-sdk",
            "auto_tier_reviews": True,
            "tasks": [
                {
                    "node_id": "fn-sign-webhook",
                    "tier": "L5",
                    "unit_id": "u1",
                    "story_id": "us-1",
                    "module_id": "mod-webhooks",
                    "slice_id": "slice-1",
                    "file_path": "src/webhooks/sign.rs",
                    "language": "rust",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                mb.materialize(blueprint, Path(td))


if __name__ == "__main__":
    unittest.main()
