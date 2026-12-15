"""Sprint 2 unit, cross-check, and benchmark runner tests."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry
from algos import branch_bound, brute_force, dp, graph_based
from core import benchmark
from core.fragmenter import fragment_file
from core.overlap import build_overlap_matrix


class TestGraphBased(unittest.TestCase):
    def test_edge_cases_and_registry(self) -> None:
        self.assertEqual(graph_based.solve([], [])["order"], [])
        self.assertEqual(graph_based.solve([b"only"], [[0]])["order"], [0])

        frags = [b"alpha" * 4, b"bravo" * 4, b"charlie" * 4, b"delta" * 4]
        W_zero = [[0] * 4 for _ in range(4)]
        res = contract.run_algo(graph_based.solve, frags, W_zero, algo_name="Graph-Based")
        self.assertEqual(sorted(res["order"]), [0, 1, 2, 3])
        self.assertEqual(res["total_overlap"], 0)

        algos = registry.get_algorithms()
        self.assertEqual(len(algos), 5)
        self.assertTrue(all(not entry["is_demo"] for entry in algos))

    def test_reconstructs_sample_files(self) -> None:
        sample_text = (ROOT / "data" / "sample_text.txt").read_bytes()
        for n in (10, 25):
            frags, true_order = fragment_file(sample_text, num_fragments=n, overlap_size=16, seed=42)
            W = build_overlap_matrix(frags)
            res = contract.run_algo(
                graph_based.solve,
                frags,
                W,
                true_order=true_order,
                algo_name="Graph-Based",
            )
            self.assertFalse(res["skipped"])
            self.assertEqual(res["order"], true_order)
            self.assertEqual(res["accuracy"], 1.0)
            self.assertTrue(res["exact_match"])
            self.assertEqual(contract.merge_fragments(frags, res["order"], W=W), sample_text)

    def test_two_opt_improves_or_matches_nearest_neighbor(self) -> None:
        # Construct an asymmetric matrix where nearest-neighbor gets trapped and 2-opt repairs it.
        W = [
            [0, 20, 1, 1],
            [1, 0, 1, 20],
            [1, 20, 0, 1],
            [1, 1, 15, 0],
        ]
        frags = [b"x" * 24 for _ in range(4)]
        nn_path, nn_total, _ = graph_based._nearest_neighbor_best(W, 4)
        res = contract.run_algo(graph_based.solve, frags, W, algo_name="Graph-Based")
        opt = contract.run_algo(contract.trusted_optimal_solve, frags, W, algo_name="Trusted")
        self.assertGreaterEqual(res["total_overlap"], nn_total)
        self.assertLessEqual(res["total_overlap"], opt["total_overlap"])
        self.assertEqual(len(res["steps"]), 3)
        self.assertEqual(sorted(nn_path), [0, 1, 2, 3])

    def test_scales_to_100_fragments(self) -> None:
        payload = benchmark.make_varied_payload(40_000, seed=77)
        frags, true_order = fragment_file(payload, num_fragments=100, overlap_size=16, seed=9)
        W = build_overlap_matrix(frags)
        res = contract.run_algo(
            graph_based.solve,
            frags,
            W,
            true_order=true_order,
            algo_name="Graph-Based",
        )
        self.assertFalse(res["skipped"])
        self.assertEqual(res["order"], true_order)
        self.assertLess(res["time_sec"], 2.0)


class TestMeerabReview(unittest.TestCase):
    def test_dp_and_branch_bound_match_brute_force_5_to_9(self) -> None:
        for n in (5, 7, 9):
            for seed in (1, 2, 3, 4):
                frags, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=0.3)
                bf = contract.run_algo(brute_force.solve, frags, W, algo_name="Brute Force")
                dp_res = contract.run_algo(dp.solve, frags, W, algo_name="Dynamic Programming")
                bb_res = contract.run_algo(
                    branch_bound.solve, frags, W, algo_name="Branch and Bound"
                )
                self.assertEqual(dp_res["total_overlap"], bf["total_overlap"])
                self.assertEqual(bb_res["total_overlap"], bf["total_overlap"])


class TestBenchmarkRunner(unittest.TestCase):
    def test_benchmark_instance_returns_all_five_algorithms(self) -> None:
        sample_text = (ROOT / "data" / "sample_text.txt").read_bytes()
        rows = benchmark.benchmark_instance(
            data=sample_text,
            num_fragments=7,
            overlap_size=16,
            seed=42,
            timeout_sec=20.0,
        )
        self.assertEqual(len(rows), 5)
        self.assertEqual([r["algorithm"] for r in rows], list(contract.ALGORITHM_NAMES))
        for r in rows:
            self.assertEqual(list(r.keys()), contract.RESULT_COLUMNS)
            self.assertFalse(r["is_demo"])
            self.assertFalse(r["timeout"])
            self.assertFalse(r["skipped"])
            self.assertEqual(r["gap_to_optimal"], 0.0)

    def test_timeout_records_instead_of_hanging(self) -> None:
        tests_dir = ROOT / "tests"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", dir=tests_dir, delete=False, encoding="utf-8"
        ) as tmp:
            tmp.write(
                "import time\n"
                "def solve(fragments, W):\n"
                "    time.sleep(5)\n"
                "    return {'order': list(range(len(fragments)))}\n"
            )
            tmp_path = Path(tmp.name)

        mod_name = f"tests.{tmp_path.stem}"
        try:
            fake_entry = {
                "name": "Slow Test Solver",
                "label": "Slow Test Solver",
                "solve": lambda f, W: {"order": list(range(len(f)))},
                "is_demo": False,
                "module": mod_name,
            }
            payload = benchmark.make_varied_payload(4_000, seed=1)
            rows = benchmark.benchmark_instance(
                data=payload,
                num_fragments=5,
                overlap_size=16,
                seed=1,
                timeout_sec=0.5,
                always_isolate=True,
                algorithms=[fake_entry],
            )
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0]["timeout"])
            self.assertFalse(rows[0]["skipped"])
            self.assertIn("Timed out", rows[0]["skip_reason"])
        finally:
            if tmp_path.exists():
                os.unlink(tmp_path)

    def test_run_benchmark_suite_writes_csv_and_exact_algos_agree(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "results.csv"
            df = benchmark.run_benchmark_suite(
                output_csv=csv_path,
                seeds=(1, 2),
                fragment_counts=(5, 7, 9),
                timeout_sec=20.0,
            )
            self.assertTrue(csv_path.is_file())
            loaded = pd.read_csv(csv_path)
            self.assertEqual(list(loaded.columns), contract.RESULT_COLUMNS)
            self.assertEqual(set(loaded["algorithm"]), set(contract.ALGORITHM_NAMES))
            self.assertEqual(len(df), 3 * 2 * 5)

            # All three exact algorithms must always agree on total_overlap for every (n, seed).
            exact_df = loaded[loaded["algorithm"].isin(benchmark.EXACT_ALGORITHMS)]
            for (_, _), grp in exact_df.groupby(["num_fragments", "seed"]):
                self.assertEqual(grp["total_overlap"].nunique(), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
