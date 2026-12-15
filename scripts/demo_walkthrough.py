"""Five-minute demo walkthrough for the reconstruction engine (Sprint 3, Meerab).

Run from the repository root:

    python scripts/demo_walkthrough.py

Console rehearsal of the demo defined in report/05_demo_script.md:

1. load the sample file and fragment it (8 fragments, overlap 16, seed 42);
2. show the shuffled fragments and the overlap matrix W;
3. run all five registered algorithms through `contract.run_algo`;
4. replay Greedy's joins step by step;
5. merge the reconstruction and verify the byte-exact round trip;
6. scale to 50 fragments where only the heuristics finish.

The visuals (fragment strips, graph view, heatmap, replay slider, charts) live
in the Streamlit dashboard:  streamlit run dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract
import registry
from core.fragmenter import fragment_file
from core.overlap import build_overlap_matrix

DEMO_FRAGMENTS = 8
DEMO_OVERLAP = 16
DEMO_SEED = 42
LARGE_FRAGMENTS = 50


def _preview(data: bytes, length: int = 60) -> str:
    text = data[:length].decode("utf-8", errors="replace").replace("\n", " ")
    return f"{text}..." if len(data) > length else text


def run_demo() -> None:
    sample_path = ROOT_DIR / "data" / "sample_text.txt"
    data = sample_path.read_bytes()

    print("=" * 72)
    print("STEP 1 - The file")
    print("=" * 72)
    print(f"Source : {sample_path.relative_to(ROOT_DIR)}  ({len(data):,} bytes of varied prose)")
    print(f"Preview: {_preview(data)}")

    print()
    print("=" * 72)
    print(f"STEP 2 - Shred it into {DEMO_FRAGMENTS} fragments (overlap {DEMO_OVERLAP} bytes, seed {DEMO_SEED})")
    print("=" * 72)
    fragments, true_order = fragment_file(
        data, num_fragments=DEMO_FRAGMENTS, overlap_size=DEMO_OVERLAP, seed=DEMO_SEED
    )
    shuffled_position = [0] * DEMO_FRAGMENTS
    for pos, frag_idx in enumerate(true_order):
        shuffled_position[frag_idx] = pos
    print(f"True order (reconstruction target) : {true_order}")
    print(f"Shuffled positions of fragments    : {shuffled_position}")
    print(f"Fragment lengths                   : {[len(f) for f in fragments]}")
    for idx in range(3):
        print(f"  fragment {idx} starts with: {_preview(fragments[idx], 40)!r}")

    print()
    print("=" * 72)
    print("STEP 3 - The overlap matrix W (rows = from, columns = to)")
    print("=" * 72)
    W = build_overlap_matrix(fragments)
    header = "      " + "".join(f"{j:>6d}" for j in range(DEMO_FRAGMENTS))
    print(header)
    for i in range(DEMO_FRAGMENTS):
        print(f"  {i:>3d} " + "".join(f"{W[i][j]:>6d}" for j in range(DEMO_FRAGMENTS)))

    print()
    print("=" * 72)
    print(f"STEP 4 - Run all {len(registry.get_algorithms())} algorithms at {DEMO_FRAGMENTS} fragments")
    print("=" * 72)
    results = []
    for entry in registry.get_algorithms():
        res = contract.run_algo(
            entry["solve"],
            fragments,
            W,
            true_order=true_order,
            algo_name=entry["name"],
            is_demo=entry["is_demo"],
        )
        results.append(res)
        flag = " [demo]" if entry["is_demo"] else ""
        print(
            f"{entry['name']:<22}{flag:<8}"
            f"time={res['time_sec']:.4f}s  overlap={res['total_overlap']:>4}  "
            f"nodes={res['nodes_explored']:>8}  accuracy={res['accuracy']:.2f}  "
            f"exact={res['exact_match']}"
        )

    print()
    print("=" * 72)
    print("STEP 5 - Step replay: how Greedy chained the fragments")
    print("=" * 72)
    greedy = next(r for r in results if r["algorithm"] == "Greedy")
    chains: list[list[int]] = []
    for u, v in greedy["steps"]:
        chain_u = next((c for c in chains if c[-1] == u), None)
        if chain_u is None:
            chain_u = [u]
            chains.append(chain_u)
        chain_v = next((c for c in chains if c[0] == v), None)
        if chain_v is None:
            chain_u.append(v)
        elif chain_v is chain_u:
            print(f"  join {u} -> {v}: cycle prevented (Union-Find)")
        else:
            chain_u.extend(chain_v)
            chains.remove(chain_v)
        print(f"  join {u} -> {v}: chains = {chains}")
    print("  (the Streamlit dashboard animates this same steps list on a slider)")

    print()
    print("=" * 72)
    print("STEP 6 - Verify the reconstruction is byte-exact")
    print("=" * 72)
    reconstructed = contract.merge_fragments(fragments, greedy["order"], W=W)
    match = reconstructed == data
    print(f"merge_fragments(...) == original file : {match}")
    if not match:
        raise SystemExit("Demo reconstruction did not reproduce the original bytes")

    print()
    print("=" * 72)
    print(f"STEP 7 - Scale up: {LARGE_FRAGMENTS} fragments (exact solvers must refuse)")
    print("=" * 72)
    fragments, true_order = fragment_file(
        data, num_fragments=LARGE_FRAGMENTS, overlap_size=DEMO_OVERLAP, seed=DEMO_SEED
    )
    W = build_overlap_matrix(fragments)
    for entry in registry.get_algorithms():
        res = contract.run_algo(
            entry["solve"],
            fragments,
            W,
            true_order=true_order,
            algo_name=entry["name"],
            is_demo=entry["is_demo"],
        )
        if res["skipped"]:
            print(f"{entry['name']:<22} skipped : {res['skip_reason']}")
        else:
            print(
                f"{entry['name']:<22} time={res['time_sec']:.4f}s  "
                f"accuracy={res['accuracy']:.2f}  exact={res['exact_match']}"
            )

    print()
    print("Demo complete. Open the dashboard for the visual version of these steps:")
    print("  streamlit run dashboard/app.py")


if __name__ == "__main__":
    run_demo()
