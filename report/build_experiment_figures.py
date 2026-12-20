"""Regenerate the final report's figures and measured results from Sprint 3."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COLORS = {
    "Brute Force": "#1b5942", "Greedy": "#e66825", "Dynamic Programming": "#709c70",
    "Graph-Based": "#aa481d", "Branch and Bound": "#408a72",
}


def main():
    rows = pd.read_csv(ROOT / "results/sprint3.csv")
    finished = rows[~rows.skipped & ~rows.timeout]
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), layout="constrained")
    figure.set_facecolor("#fcf8eb")
    for axis in axes:
        axis.set_facecolor("#fcf8eb")
        axis.grid(alpha=.25)
    for name, color in COLORS.items():
        subset = finished[finished.algorithm == name]
        runtime = subset[(subset.experiment == "fragment_count") & (subset.time_sec > 0)]
        accuracy = subset[subset.experiment == "overlap_size"]
        for axis, data, x, y in (
            (axes[0], runtime, "num_fragments", "time_sec"),
            (axes[1], accuracy, "overlap_size", "accuracy"),
        ):
            data = data.groupby(x)[y].mean()
            axis.plot(data.index, data.values, "-o", label=name, color=color, alpha=.88)
    axes[0].set(title="Runtime by fragment count", xlabel="Fragments", ylabel="Mean seconds", yscale="log")
    axes[1].set(title="Accuracy by planted overlap", xlabel="Planted bytes", ylabel="Mean position accuracy", ylim=(-.03, 1.04))
    axes[1].set_xticks([4, 8, 16, 32])
    axes[0].legend(fontsize=8, loc="best")
    figure.savefig(ROOT / "report/sprint3-figures.png", dpi=150)
    plt.close(figure)

    scaling = finished[finished.experiment == "fragment_count"]
    overlap = finished[finished.experiment == "overlap_size"]
    dp_keys = ["experiment", "seed", "num_fragments", "file_size_bytes", "overlap_size"]
    dp = finished[finished.algorithm == "Dynamic Programming"][dp_keys]
    comparable = finished[finished.algorithm.isin(["Greedy", "Graph-Based"])].merge(dp, on=dp_keys)
    lines = [
        "# Sprint 3 measured results", "",
        f"The CSV contains {len(rows)} recorded trials. {len(finished)} completed, "
        f"{int(rows.timeout.sum())} timed out, and {int((rows.skipped & ~rows.timeout).sum())} were skipped.",
        "",
        "![Mean runtime rises with fragment count. Position accuracy is grouped by planted overlap.](sprint3-figures.png)",
        "",
        "## Fragment-count sweep", "",
        "| Algorithm | Largest completed count | Mean runtime at 9 fragments (ms) |",
        "|---|---:|---:|",
    ]
    for name in COLORS:
        curve = scaling[scaling.algorithm == name]
        lines.append(f"| {name} | {curve.num_fragments.max():g} | {curve[curve.num_fragments == 9].time_sec.mean()*1000:.3f} |")
    lines += [
        "", "## Overlap sweep", "",
        "| Planted overlap | Mean position accuracy | Mean selected overlap |",
        "|---:|---:|---:|",
    ]
    for size, sample in overlap.groupby("overlap_size"):
        lines.append(f"| {size} B | {sample.accuracy.mean():.1%} | {sample.total_overlap.mean():.1f} B |")
    lines += [
        "", "The 4-byte condition is a threshold control. With varied data, planted 4-byte matches disappear "
        "from the matrix because matching starts at 8 bytes. A solver can therefore maximize the score "
        "even when its fragment order differs from the original.",
        "", "## Gap where DP completed", "",
        "| Heuristic | Matched trials | Mean gap | Largest gap |",
        "|---|---:|---:|---:|",
    ]
    for name, data in comparable.groupby("algorithm"):
        lines.append(f"| {name} | {len(data)} | {data.gap_to_optimal.mean():.2%} | {data.gap_to_optimal.max():.2%} |")
    lines += [
        "", "File-size trials pair exact solvers with 12 fragments and heuristics with 50, "
        "so a shared file size does not give these groups equivalent search workloads. "
        "Use the Experiments view to compare file sizes within a solver.",
        "", "Reproduce the evidence with `python -m core.benchmark --output results/sprint3.csv` "
        "and `python report/build_experiment_figures.py`. Timings include machine-to-machine variation.", "",
    ]
    (ROOT / "report/06_results.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
