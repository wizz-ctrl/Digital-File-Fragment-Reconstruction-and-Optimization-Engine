import base64
import unittest

from core.overlap import build_overlap_matrix
from contract import make_fake_instance, merge_fragments
from web.server import _handle_run


class WebReconstructionTests(unittest.TestCase):
    def test_noisy_reconstruction_download_only_removes_matching_bytes(self):
        run = _handle_run({
            "source_mode": "synthetic", "noise": 1, "seed": 42,
            "selected_algos": ["Greedy"],
        })
        fragments, search_matrix, _ = make_fake_instance(8, 16, 42, 1)
        row = run["results"][0]
        expected = merge_fragments(fragments, row["order"], W=build_overlap_matrix(fragments))
        self.assertNotEqual(expected, merge_fragments(fragments, row["order"], W=search_matrix))
        self.assertEqual(expected, base64.b64decode(row["download_b64"]))
        self.assertEqual(search_matrix, run["W"])

    def test_sample_with_all_five_algorithms(self):
        run = _handle_run({"sample_name": "sample_text.txt", "num_fragments": 5})
        self.assertEqual(len(run["results"]), 5)
        for row in run["results"]:
            self.assertTrue(row["exact_match"], row["algorithm"])
