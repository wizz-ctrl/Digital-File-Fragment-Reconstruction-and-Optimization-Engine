"""Regenerate the scaling and memory tables of report/03_complexity.md.

Run from the repository root:

    python scripts/measure_complexity.py

Uses the same instance family as the report (`contract.make_fake_instance`,
overlap 16, noise 0.3, seed 7). Runtimes are wall-clock around a direct solver
call and are indicative of the machine they run on; node and state counts are
hardware independent. The raw rows are saved to
`results/complexity_measurements.csv`.
"""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path
from typing import Any, Callable

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract
from algos import branch_bound, brute_force, dp

CSV_PATH = ROOT_DIR / "results" / "complexity_measurements.csv"
SCALING_NS = (8, 9, 10, 12, 14, 16, 18)
MEMORY_NS = (10, 14, 18)


def _timed_solve(solve_fn: Callable[[list[bytes], list[list[int]]], dict], fragments, W) -> dict[str, Any]:
    """Call a solver directly and return the raw result plus wall-clock seconds."""
    start = time.perf_counter()
    raw = solve_fn(fragments, W)
    return {"raw": raw, "seconds": time.perf_counter() - start}


def measure() -> list[dict[str, Any]]:
    """Measure the scaling table rows for every n, plus DP peak memory rows."""
    rows: list[dict[str, Any]] = []
    for n in SCALING_NS:
        fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=7, noise=0.3)

        row: dict[str, Any] = {"n": n, "noise": 0.3}

        if n <= brute_force.MAX_FRAGMENTS:
            bf = _timed_solve(brute_force.solve, fragments, W)
            row["bf_nodes"] = bf["raw"]["nodes_explored"]
            row["bf_seconds"] = round(bf["seconds"], 3)
        else:
            row["bf_nodes"] = None
            row["bf_seconds"] = None

        dp_res = _timed_solve(dp.solve, fragments, W)
        row["dp_states"] = dp_res["raw"]["nodes_explored"]
        row["dp_seconds"] = round(dp_res["seconds"], 3)

        bb = _timed_solve(branch_bound.solve, fragments, W)
        row["bb_explored"] = bb["raw"]["nodes_explored"]
        row["bb_cut"] = bb["raw"].get("nodes_cut", 0)
        row["bb_seconds"] = round(bb["seconds"], 3)

        # Cross-solver agreement on this instance.
        bf_total = (
            contract.total_overlap(brute_force.solve(fragments, W)["order"], W)
            if n <= brute_force.MAX_FRAGMENTS
            else None
        )
        dp_total = contract.total_overlap(dp_res["raw"]["order"], W)
        bb_total = contract.total_overlap(bb["raw"]["order"], W)
        known = [t for t in (bf_total, dp_total, bb_total) if t is not None]
        row["optimal_total"] = known[0]
        row["all_agree"] = len(set(known)) == 1
        rows.append(row)

    # Peak memory of the DP solver through the tracing wrapper (report/03 §5).
    for n in MEMORY_NS:
        fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=7, noise=0.3)
        traced = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
        rows.append(
            {
                "n": n,
                "noise": 0.3,
                "dp_peak_memory_kb": traced["peak_memory_kb"],
                "dp_states": traced["nodes_explored"],
            }
        )
    return rows


def main() -> int:
    rows = measure()
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("Scaling table (report/03 §4):")
    print("| n | Brute Force | DP states | DP time | B&B explored | B&B cut | B&B time |")
    print("|---|---|---|---|---|---|---|")
    for row in rows:
        if "bf_seconds" not in row:
            continue
        bf = f"{row['bf_nodes']:,} nodes, {row['bf_seconds']:.3f} s" if row["bf_nodes"] else "skipped (cap 10)"
        print(
            f"| {row['n']} | {bf} | {row['dp_states']:,} | {row['dp_seconds']:.3f} s "
            f"| {row['bb_explored']:,} | {row['bb_cut']:,} | {row['bb_seconds']:.3f} s |"
        )

    print("\nDP peak memory (report/03 §5):")
    print("| Fragments | Reachable states | Traced peak memory |")
    print("|---|---|---|")
    for row in rows:
        if "dp_peak_memory_kb" not in row:
            continue
        print(f"| {row['n']} | {row['dp_states']:,} | {row['dp_peak_memory_kb']:.0f} KB |")

    print(f"\nRaw rows written to {CSV_PATH.relative_to(ROOT_DIR)}")
    disagree = [r for r in rows if r.get("all_agree") is False]
    if disagree:
        print(f"WARNING: {len(disagree)} row(s) where the exact solvers disagreed!")
        return 1
    print("All exact solvers agreed on every measured instance.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
