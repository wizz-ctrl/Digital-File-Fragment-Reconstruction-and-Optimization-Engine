"""Sprint 3 tests: sample-data round trips, 50-case exact agreement, and evidence."""

from __future__ import annotations

import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "scripts"))

import contract  # noqa: E402
from algos import branch_bound, brute_force, dp, graph_based, greedy  # noqa: E402
import run_verification  # noqa: E402
from core.fragmenter import fragment_file  # noqa: E402
from core.overlap import build_overlap_matrix  # noqa: E402

SAMPLE_SIZES = {
    "sample_text.txt": (5, 10, 25),
    "sample_image.jpg": (5, 10),
    "sample_document.pdf": (5, 8),
}


class TestSampleFiles(unittest.TestCase):
    def test_sample_files_round_trip_with_all_solver_families(self) -> None:
        """Every committed sample file reconstructs byte-exactly at sprint test sizes."""
        for file_name, sizes in SAMPLE_SIZES.items():
            data = (ROOT / "data" / file_name).read_bytes()
            for n in sizes:
                fragments, true_order = fragment_file(data, num_fragments=n, overlap_size=16, seed=42)
                W = build_overlap_matrix(fragments)

                # Exact-order merge must reproduce the file byte for byte. This
                # fails when an accidental overlap exceeds the planted overlap
                # size, so it also guards the data itself.
                merged = contract.merge_fragments(fragments, true_order, W=W)
                self.assertEqual(merged, data, f"{file_name} n={n}: true-order merge broke")

                solvers = (
                    (greedy.solve, "Greedy", 10_000),
                    (graph_based.solve, "Graph-Based", 10_000),
                    (brute_force.solve, "Brute Force", 10),
                    (dp.solve, "Dynamic Programming", 18),
                    (branch_bound.solve, "Branch and Bound", 18),
                )
                for solver, name, cap in solvers:
                    if n > cap:
                        continue
                    res = contract.run_algo(solver, fragments, W, true_order=true_order, algo_name=name)
                    self.assertFalse(res["skipped"], f"{name} skipped on {file_name} n={n}")
                    self.assertEqual(res["total_overlap"], (n - 1) * 16, f"{name} n={n} not optimal")
                    self.assertTrue(res["exact_match"], f"{name} n={n} did not match true order")
                    self.assertEqual(
                        contract.merge_fragments(fragments, res["order"], W=W),
                        data,
                        f"{name} n={n} merge not byte-exact",
                    )

    def test_sample_text_boundaries_clean_across_fragment_counts(self) -> None:
        """No fragment count in 4..100 produces an accidental overlap above the planted one."""
        import make_sample_text

        problems = make_sample_text.verify_sample(ROOT / "data" / "sample_text.txt", overlap=16)
        self.assertEqual(problems, [])


class TestFiftyCaseVerification(unittest.TestCase):
    def test_deterministic_subset_agrees_in_process(self) -> None:
        """The first 12 verification cases agree when recomputed on this machine."""
        for case in range(1, 13):
            seed = 100 + case
            n = 5 + (seed % 6)
            noise = (0.0, 0.2, 0.4)[case % 3]
            row = run_verification.run_case(seed, n, noise)
            self.assertTrue(row["all_agree"], f"case {case} (seed {seed}, n={n}) disagreed")
            self.assertTrue(row["branch_bound_cheaper_than_brute_force"])

    def test_committed_evidence_is_complete_and_current(self) -> None:
        """The committed evidence CSV has 50 agreeing rows and matches a fresh recomputation."""
        csv_path = ROOT / "results" / "exact_agreement_50cases.csv"
        self.assertTrue(csv_path.is_file(), "commit results/exact_agreement_50cases.csv")
        with csv_path.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 50)
        self.assertTrue(all(r["all_agree"] == "True" for r in rows))
        self.assertEqual(
            sum(1 for r in rows if r["trusted_total"]),
            33,
            "expected 33 cases (n <= 8) to include a trusted reference total",
        )

        # Spot-check three rows against a fresh deterministic recomputation.
        for case in (1, 25, 50):
            seed = 100 + case
            fresh = run_verification.run_case(seed, 5 + (seed % 6), (0.0, 0.2, 0.4)[case % 3])
            stored = rows[case - 1]
            self.assertEqual(int(stored["optimal_total_overlap"]), fresh["optimal_total_overlap"])
            self.assertEqual(int(stored["brute_force_nodes"]), fresh["brute_force_nodes"])
            self.assertEqual(
                int(stored["branch_bound_nodes_explored"]), fresh["branch_bound_nodes_explored"]
            )

    def test_evidence_log_reports_success(self) -> None:
        evidence = (ROOT / "results" / "verification_evidence.txt")
        self.assertTrue(evidence.is_file(), "commit results/verification_evidence.txt")
        self.assertIn("ALL CHECKS PASSED", evidence.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
