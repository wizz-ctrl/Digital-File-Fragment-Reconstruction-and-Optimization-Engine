"""Run from the repository root with python -m tests.verify_exact_50."""
import csv
from pathlib import Path

from algos import branch_bound, brute_force, dp
from contract import make_fake_instance, total_overlap, validate_order


def main():
    rows = []
    for seed in range(1, 51):
        count = 5 + seed % 4
        noise = (0, .25, .5, .75, 1)[seed % 5]
        fragments, weights, _ = make_fake_instance(count, 16, seed, noise)
        totals = [
            total_overlap(validate_order(solver.solve(fragments, weights)["order"], count), weights)
            for solver in (brute_force, dp, branch_bound)
        ]
        if len(set(totals)) != 1:
            raise AssertionError(f"Exact solvers disagree on seed {seed}: {totals}")
        rows.append((seed, count, noise, *totals))
    target = Path("results/exact-verification.csv")
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("seed", "fragments", "noise", "brute_force", "dynamic_programming", "branch_and_bound"))
        writer.writerows(rows)
    print(f"All 50 cases agree. Evidence saved to {target}")


if __name__ == "__main__":
    main()
