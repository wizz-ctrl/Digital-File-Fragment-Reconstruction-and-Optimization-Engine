"""Verification tests for the exact algorithms against the trusted reference."""

from __future__ import annotations

import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry
from algos import branch_bound, brute_force, dp
from core.fragmenter import fragment_file
from core.overlap import build_overlap_matrix


def _varied_text_bytes(size: int = 12_000, seed: int = 123) -> bytes:
    """Generate deterministic non-repetitive prose-like ASCII bytes."""
    rng = random.Random(seed)
    words = [
        "algorithm", "fragment", "overlap", "matrix", "hamiltonian", "superstring",
        "greedy", "graph", "dynamic", "branch", "bound", "memory", "runtime",
        "benchmark", "reconstruction", "payload", "stream", "byte", "sequence",
        "path", "edge", "vertex", "cycle", "chain", "optimize", "verify",
    ]
    out: list[str] = []
    total = 0
    idx = 0
    while total < size:
        token = f"{rng.choice(words)}-{idx:04d}-{rng.randint(100, 999)} "
        out.append(token)
        total += len(token)
        idx += 1
    return "".join(out).encode("utf-8")[:size]


class TestBruteForce(unittest.TestCase):
    def test_matches_trusted_solver_on_20_fake_instances(self) -> None:
        checked = 0
        for seed in range(1, 11):
            n = (5, 6, 7, 8)[seed % 4]
            for noise in (0.0, 0.5):
                fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=noise)
                trusted = contract.run_algo(
                    contract.trusted_optimal_solve, fragments, W, algo_name="Trusted"
                )
                result = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
                self.assertFalse(trusted["skipped"])
                self.assertFalse(result["skipped"])
                self.assertEqual(result["total_overlap"], trusted["total_overlap"])
                self.assertEqual(result["nodes_explored"], math.factorial(n))
                checked += 1
        self.assertEqual(checked, 20)

    def test_skips_above_ten_fragments(self) -> None:
        fragments, W, _ = contract.make_fake_instance(n=11, overlap=16, seed=5)
        result = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
        self.assertTrue(result["skipped"])
        self.assertIn("10", result["skip_reason"])

    def test_reconstructs_varied_text_end_to_end(self) -> None:
        data = _varied_text_bytes(size=15_000, seed=2026)
        fragments, true_order = fragment_file(data, num_fragments=5, overlap_size=16, seed=42)
        W = build_overlap_matrix(fragments)
        result = contract.run_algo(
            brute_force.solve, fragments, W, true_order=true_order, algo_name="Brute Force"
        )
        self.assertFalse(result["skipped"])
        self.assertEqual(result["order"], true_order)
        self.assertEqual(result["accuracy"], 1.0)
        merged = contract.merge_fragments(fragments, result["order"], W=W)
        self.assertEqual(merged, data)

    def test_handles_zero_overlap_matrix(self) -> None:
        fragments = [b"alpha" * 4, b"bravo" * 4, b"charlie" * 4, b"delta" * 4]
        W = [[0] * 4 for _ in range(4)]
        result = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
        self.assertEqual(sorted(result["order"]), [0, 1, 2, 3])
        self.assertEqual(result["total_overlap"], 0)
        self.assertEqual(result["nodes_explored"], math.factorial(4))

    def test_registry_loads_brute_force_as_real(self) -> None:
        entry = registry.get_algorithm("Brute Force")
        self.assertFalse(entry["is_demo"])
        self.assertEqual(entry["label"], "Brute Force")


class TestDynamicProgramming(unittest.TestCase):
    def test_matches_trusted_solver_on_20_fake_instances(self) -> None:
        checked = 0
        for seed in range(1, 11):
            n = (5, 6, 7, 8)[seed % 4]
            for noise in (0.0, 0.5):
                fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=noise)
                trusted = contract.run_algo(
                    contract.trusted_optimal_solve, fragments, W, algo_name="Trusted"
                )
                result = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
                self.assertFalse(trusted["skipped"])
                self.assertFalse(result["skipped"])
                self.assertEqual(result["total_overlap"], trusted["total_overlap"])
                self.assertEqual(result["nodes_explored"], n * 2 ** (n - 1))
                checked += 1
        self.assertEqual(checked, 20)

    def test_matches_brute_force_on_larger_instances(self) -> None:
        for n in (9, 10):
            fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=11, noise=0.2)
            brute = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
            result = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
            self.assertFalse(brute["skipped"])
            self.assertFalse(result["skipped"])
            self.assertEqual(result["total_overlap"], brute["total_overlap"])

    def test_skips_above_eighteen_fragments(self) -> None:
        fragments, W, _ = contract.make_fake_instance(n=19, overlap=16, seed=5)
        result = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
        self.assertTrue(result["skipped"])
        self.assertIn("18", result["skip_reason"])

    def test_reconstructs_varied_text_end_to_end(self) -> None:
        data = _varied_text_bytes(size=15_000, seed=2026)
        fragments, true_order = fragment_file(data, num_fragments=5, overlap_size=16, seed=42)
        W = build_overlap_matrix(fragments)
        result = contract.run_algo(
            dp.solve, fragments, W, true_order=true_order, algo_name="Dynamic Programming"
        )
        self.assertFalse(result["skipped"])
        self.assertEqual(result["order"], true_order)
        self.assertEqual(result["accuracy"], 1.0)
        merged = contract.merge_fragments(fragments, result["order"], W=W)
        self.assertEqual(merged, data)

    def test_handles_zero_overlap_matrix(self) -> None:
        fragments = [b"alpha" * 4, b"bravo" * 4, b"charlie" * 4, b"delta" * 4]
        W = [[0] * 4 for _ in range(4)]
        result = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
        self.assertEqual(sorted(result["order"]), [0, 1, 2, 3])
        self.assertEqual(result["total_overlap"], 0)

    def test_registry_loads_dp_as_real(self) -> None:
        entry = registry.get_algorithm("Dynamic Programming")
        self.assertFalse(entry["is_demo"])
        self.assertEqual(entry["label"], "Dynamic Programming")


class TestBranchAndBound(unittest.TestCase):
    def test_matches_trusted_solver_on_20_fake_instances(self) -> None:
        checked = 0
        for seed in range(1, 11):
            n = (5, 6, 7, 8)[seed % 4]
            for noise in (0.0, 0.5):
                fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=noise)
                trusted = contract.run_algo(
                    contract.trusted_optimal_solve, fragments, W, algo_name="Trusted"
                )
                result = contract.run_algo(
                    branch_bound.solve, fragments, W, algo_name="Branch and Bound"
                )
                self.assertFalse(trusted["skipped"])
                self.assertFalse(result["skipped"])
                self.assertEqual(result["total_overlap"], trusted["total_overlap"])
                checked += 1
        self.assertEqual(checked, 20)

    def test_matches_dp_on_larger_instances(self) -> None:
        for n in (12, 15):
            fragments, W, _ = contract.make_fake_instance(n=n, overlap=8, seed=2, noise=0.5)
            dp_result = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
            result = contract.run_algo(
                branch_bound.solve, fragments, W, algo_name="Branch and Bound"
            )
            self.assertFalse(dp_result["skipped"])
            self.assertFalse(result["skipped"])
            self.assertEqual(result["total_overlap"], dp_result["total_overlap"])

    def test_skips_above_eighteen_fragments(self) -> None:
        fragments, W, _ = contract.make_fake_instance(n=19, overlap=16, seed=5)
        result = contract.run_algo(
            branch_bound.solve, fragments, W, algo_name="Branch and Bound"
        )
        self.assertTrue(result["skipped"])
        self.assertIn("18", result["skip_reason"])

    def test_reconstructs_varied_text_end_to_end(self) -> None:
        data = _varied_text_bytes(size=15_000, seed=2026)
        fragments, true_order = fragment_file(data, num_fragments=5, overlap_size=16, seed=42)
        W = build_overlap_matrix(fragments)
        result = contract.run_algo(
            branch_bound.solve,
            fragments,
            W,
            true_order=true_order,
            algo_name="Branch and Bound",
        )
        self.assertFalse(result["skipped"])
        self.assertEqual(result["order"], true_order)
        self.assertEqual(result["accuracy"], 1.0)
        merged = contract.merge_fragments(fragments, result["order"], W=W)
        self.assertEqual(merged, data)

    def test_handles_zero_overlap_matrix(self) -> None:
        fragments = [b"alpha" * 4, b"bravo" * 4, b"charlie" * 4, b"delta" * 4]
        W = [[0] * 4 for _ in range(4)]
        result = contract.run_algo(
            branch_bound.solve, fragments, W, algo_name="Branch and Bound"
        )
        self.assertEqual(sorted(result["order"]), [0, 1, 2, 3])
        self.assertEqual(result["total_overlap"], 0)

    def test_explores_fewer_nodes_than_brute_force(self) -> None:
        fragments, W, _ = contract.make_fake_instance(n=8, overlap=16, seed=1, noise=0.6)
        brute = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
        result = contract.run_algo(
            branch_bound.solve, fragments, W, algo_name="Branch and Bound"
        )
        self.assertEqual(result["total_overlap"], brute["total_overlap"])
        self.assertLess(result["nodes_explored"], brute["nodes_explored"])

    def test_registry_loads_branch_bound_as_real(self) -> None:
        entry = registry.get_algorithm("Branch and Bound")
        self.assertFalse(entry["is_demo"])
        self.assertEqual(entry["label"], "Branch and Bound")


class TestExactAgreement(unittest.TestCase):
    def test_three_exact_algorithms_agree_on_10_random_cases(self) -> None:
        agreed = 0
        for seed in range(21, 31):
            n = 6 + (seed % 4)
            noise = 0.0 if seed % 2 == 0 else 0.3
            fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=noise)
            totals = set()
            solvers = (
                (brute_force.solve, "Brute Force"),
                (dp.solve, "Dynamic Programming"),
                (branch_bound.solve, "Branch and Bound"),
            )
            for solver, name in solvers:
                result = contract.run_algo(solver, fragments, W, algo_name=name)
                self.assertFalse(result["skipped"])
                totals.add(result["total_overlap"])
            self.assertEqual(len(totals), 1)
            agreed += 1
        self.assertEqual(agreed, 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
