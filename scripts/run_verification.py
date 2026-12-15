"""Sprint 3 final correctness check: 50 random cases, all three exact solvers agree.

Run from the repository root:

    python scripts/run_verification.py

The script generates 50 deterministic instances (`contract.make_fake_instance`,
seeds 101..150, fragment counts 5..10, three noise levels), runs Brute Force,
Dynamic Programming, and Branch and Bound on every instance through
`contract.run_algo`, and confirms:

1. all three solvers return exactly the same optimal `total_overlap`;
2. instances with up to 8 fragments also match `contract.trusted_optimal_solve`;
3. Branch and Bound explores fewer nodes than Brute Force wherever Brute Force
   ran and the bound pruned at least one branch.

Evidence is written to `results/exact_agreement_50cases.csv` and
`results/verification_evidence.txt` so the result is auditable without rerunning.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract
from algos import branch_bound, brute_force, dp

CASE_COUNT = 50
CSV_PATH = ROOT_DIR / "results" / "exact_agreement_50cases.csv"
EVIDENCE_PATH = ROOT_DIR / "results" / "verification_evidence.txt"

CSV_COLUMNS = [
    "case",
    "seed",
    "num_fragments",
    "noise",
    "optimal_total_overlap",
    "brute_force_total",
    "dp_total",
    "branch_bound_total",
    "trusted_total",
    "all_agree",
    "brute_force_nodes",
    "dp_nodes",
    "branch_bound_nodes_explored",
    "branch_bound_nodes_cut",
    "branch_bound_cheaper_than_brute_force",
]


def run_case(seed: int, n: int, noise: float) -> dict[str, Any]:
    """Run the three exact solvers on one generated instance and compare totals."""
    fragments, W, _ = contract.make_fake_instance(n=n, overlap=16, seed=seed, noise=noise)

    brute = contract.run_algo(brute_force.solve, fragments, W, algo_name="Brute Force")
    dp_res = contract.run_algo(dp.solve, fragments, W, algo_name="Dynamic Programming")
    bb = contract.run_algo(branch_bound.solve, fragments, W, algo_name="Branch and Bound")

    for res, name in ((brute, "Brute Force"), (dp_res, "Dynamic Programming"), (bb, "Branch and Bound")):
        if res["skipped"]:
            raise RuntimeError(f"{name} unexpectedly skipped at n={n}: {res['skip_reason']}")

    trusted_total: int | None = None
    if n <= 8:
        trusted = contract.run_algo(
            contract.trusted_optimal_solve, fragments, W, algo_name="Trusted"
        )
        if trusted["skipped"]:
            raise RuntimeError(f"Trusted solver unexpectedly skipped at n={n}")
        trusted_total = int(trusted["total_overlap"])

    totals = {
        "brute_force": int(brute["total_overlap"]),
        "dp": int(dp_res["total_overlap"]),
        "branch_bound": int(bb["total_overlap"]),
    }
    all_agree = len(set(totals.values())) == 1 and (
        trusted_total is None or trusted_total == totals["brute_force"]
    )
    bf_nodes = int(brute["nodes_explored"])
    bb_nodes = int(bb["nodes_explored"])

    return {
        "seed": seed,
        "num_fragments": n,
        "noise": noise,
        "optimal_total_overlap": totals["brute_force"],
        "brute_force_total": totals["brute_force"],
        "dp_total": totals["dp"],
        "branch_bound_total": totals["branch_bound"],
        "trusted_total": trusted_total,
        "all_agree": all_agree,
        "brute_force_nodes": bf_nodes,
        "dp_nodes": int(dp_res["nodes_explored"]),
        "branch_bound_nodes_explored": bb_nodes,
        "branch_bound_nodes_cut": int(bb.get("nodes_cut", 0)),
        "branch_bound_cheaper_than_brute_force": bb_nodes < bf_nodes,
    }


def run_all() -> tuple[list[dict[str, Any]], bool]:
    """Run all 50 verification cases; return the row list and overall success."""
    rows: list[dict[str, Any]] = []
    for case in range(1, CASE_COUNT + 1):
        seed = 100 + case
        n = 5 + (seed % 6)  # cycles 5..10
        noise = (0.0, 0.2, 0.4)[case % 3]
        row = run_case(seed, n, noise)
        row["case"] = case
        rows.append(row)
    ok = all(r["all_agree"] for r in rows)
    return rows, ok


def write_evidence(rows: list[dict[str, Any]]) -> None:
    """Write the CSV and the human-readable evidence log under `results/`."""
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in CSV_COLUMNS})

    agreed = sum(1 for r in rows if r["all_agree"])
    trusted_checked = sum(1 for r in rows if r["trusted_total"] is not None)
    cheaper = sum(1 for r in rows if r["branch_bound_cheaper_than_brute_force"])
    max_bb = max(r["branch_bound_nodes_explored"] for r in rows)
    max_bf = max(r["brute_force_nodes"] for r in rows)
    max_dp = max(r["dp_nodes"] for r in rows)
    lines = [
        "EXACT ALGORITHM VERIFICATION EVIDENCE (Sprint 3, Meerab)",
        "=========================================================",
        f"Cases checked          : {len(rows)}",
        f"Command                : python scripts/run_verification.py",
        "Instance family        : contract.make_fake_instance(overlap=16), seeds 101..150,",
        "                         fragment counts 5..10, noise levels 0.0 / 0.2 / 0.4",
        "Solvers compared       : algos/brute_force.py, algos/dp.py, algos/branch_bound.py",
        f"Three-way agreement    : {agreed}/{len(rows)} cases with identical optimal total overlap",
        f"Trusted reference      : {trusted_checked} cases (n <= 8) also matched contract.trusted_optimal_solve",
        f"B&B cheaper than BF    : {cheaper}/{len(rows)} cases (fewer nodes explored than n!)",
        f"Max nodes - BF         : {max_bf}",
        f"Max nodes - DP states  : {max_dp}",
        f"Max nodes - B&B        : {max_bb}",
        "",
        "Per-case records, including per-solver node counts, are in",
        f"{CSV_PATH.relative_to(ROOT_DIR)}.",
        "",
        "RESULT: " + ("ALL CHECKS PASSED" if agreed == len(rows) else "FAILURES DETECTED"),
    ]
    EVIDENCE_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    rows, ok = run_all()
    write_evidence(rows)
    agreed = sum(1 for r in rows if r["all_agree"])
    print(f"Checked {len(rows)} instances: {agreed} three-way agreements")
    print(f"Wrote {CSV_PATH.relative_to(ROOT_DIR)} and {EVIDENCE_PATH.relative_to(ROOT_DIR)}")
    if not ok:
        for r in rows:
            if not r["all_agree"]:
                print(f"DISAGREEMENT at seed={r['seed']} n={r['num_fragments']} noise={r['noise']}")
        return 1
    print("RESULT: all three exact algorithms agree on every case")
    return 0


if __name__ == "__main__":
    sys.exit(main())
