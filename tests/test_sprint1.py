"""Sprint 1 unit and end-to-end tests for starter pack, core engine, and Greedy."""

from __future__ import annotations

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import contract
import registry
from algos import greedy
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


def _naive_overlap(a: bytes, b: bytes, min_overlap: int = contract.MIN_OVERLAP) -> int:
    max_len = min(len(a), len(b))
    for length in range(max_len, min_overlap - 1, -1):
        if length > 0 and a[-length:] == b[:length]:
            return length
    return 0


class TestSprint1(unittest.TestCase):
    def test_fragmenter_roundtrip_true_order(self) -> None:
        for size in (1000, 1003, 12_345):
            data = _varied_text_bytes(size=size, seed=size)
            for n in (5, 10, 13):
                fragments, true_order = fragment_file(data, num_fragments=n, overlap_size=16, seed=7)
                self.assertEqual(len(fragments), n)
                self.assertEqual(sorted(true_order), list(range(n)))
                W = build_overlap_matrix(fragments)
                merged = contract.merge_fragments(fragments, true_order, W=W)
                self.assertEqual(merged, data)

    def test_overlap_matrix_matches_naive(self) -> None:
        rng = random.Random(99)
        frags = [
            b"AAAAABBBBBCCCCCDDDDD",
            b"CCCCCDDDDDEEEEEFFFFF",
            b"1234567890" + rng.randbytes(20),
            b"XXXXX12345678" + b"YYYYY",
            b"00000000000000000000",
        ]
        W = build_overlap_matrix(frags)
        for i in range(len(frags)):
            self.assertEqual(W[i][i], 0)
            for j in range(len(frags)):
                if i != j:
                    self.assertEqual(W[i][j], _naive_overlap(frags[i], frags[j]))

    def test_greedy_reconstructs_local_text_file_5_and_10_fragments(self) -> None:
        text_data = _varied_text_bytes(size=15_000, seed=2026)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
            tmp.write(text_data)
            tmp_path = Path(tmp.name)

        try:
            loaded_bytes = tmp_path.read_bytes()
            for num_frags in (5, 10):
                fragments, true_order = fragment_file(
                    loaded_bytes,
                    num_fragments=num_frags,
                    overlap_size=16,
                    seed=42,
                )
                W = build_overlap_matrix(fragments)
                res = contract.run_algo(
                    greedy.solve,
                    fragments,
                    W,
                    true_order=true_order,
                    algo_name="Greedy",
                )
                self.assertFalse(res["skipped"])
                self.assertEqual(res["order"], true_order)
                self.assertTrue(res["exact_match"])
                self.assertEqual(res["accuracy"], 1.0)
                self.assertGreater(res["nodes_explored"], 0)
                self.assertEqual(len(res["steps"]), num_frags - 1)

                merged = contract.merge_fragments(fragments, res["order"], W=W)
                self.assertEqual(merged, loaded_bytes)
        finally:
            os.unlink(tmp_path)

    def test_greedy_handles_disconnected_chains_and_noise(self) -> None:
        # Zero overlap matrix: Greedy must still produce a valid full permutation.
        frags = [b"alpha" * 4, b"bravo" * 4, b"charlie" * 4, b"delta" * 4]
        W_zero = [[0] * 4 for _ in range(4)]
        res_zero = contract.run_algo(greedy.solve, frags, W_zero, algo_name="Greedy")
        self.assertEqual(sorted(res_zero["order"]), [0, 1, 2, 3])
        self.assertEqual(res_zero["steps"], [])

        # Compare Greedy vs trusted_optimal_solve across seeds and noise levels.
        for seed in (1, 2, 3, 4, 5):
            for noise in (0.0, 0.5):
                f, W, true_order = contract.make_fake_instance(n=7, overlap=16, seed=seed, noise=noise)
                opt_res = contract.run_algo(
                    contract.trusted_optimal_solve, f, W, true_order=true_order, algo_name="Trusted"
                )
                grd_res = contract.run_algo(
                    greedy.solve, f, W, true_order=true_order, algo_name="Greedy"
                )
                self.assertLessEqual(grd_res["total_overlap"], opt_res["total_overlap"])
                if noise == 0.0:
                    self.assertEqual(grd_res["total_overlap"], opt_res["total_overlap"])

    def test_contract_and_registry(self) -> None:
        # Trusted solver skips > 8 fragments
        f9, W9, _ = contract.make_fake_instance(n=9, overlap=16, seed=10)
        skipped = contract.run_algo(contract.trusted_optimal_solve, f9, W9, algo_name="Trusted")
        self.assertTrue(skipped["skipped"])

        # Fake results schema matches RESULT_COLUMNS
        df = contract.generate_fake_results(seed=7)
        self.assertEqual(list(df.columns), contract.RESULT_COLUMNS)
        self.assertGreater(len(df), 0)

        # Registry loads real Greedy and demo stand-ins for unimplemented algorithms
        algos = {a["name"]: a for a in registry.get_algorithms()}
        self.assertEqual(list(algos.keys()), list(contract.ALGORITHM_NAMES))
        self.assertFalse(algos["Greedy"]["is_demo"])
        self.assertEqual(algos["Greedy"]["label"], "Greedy")
        self.assertTrue(algos["Brute Force"]["is_demo"])
        self.assertEqual(algos["Brute Force"]["label"], "Brute Force (demo)")

        core = registry.get_core()
        self.assertFalse(core["is_demo"])

        demo_inst = registry.load_instance(file_bytes=None, num_fragments=6, overlap_size=12, seed=3)
        self.assertTrue(demo_inst["is_demo"])

        real_bytes = _varied_text_bytes(size=12_000, seed=55)
        real_inst = registry.load_instance(file_bytes=real_bytes, num_fragments=6, overlap_size=16, seed=3)
        self.assertFalse(real_inst["is_demo"])
        greedy_res = contract.run_algo(
            algos["Greedy"]["solve"],
            real_inst["fragments"],
            real_inst["W"],
            true_order=real_inst["true_order"],
            algo_name=algos["Greedy"]["name"],
            is_demo=algos["Greedy"]["is_demo"],
        )
        self.assertTrue(greedy_res["exact_match"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
