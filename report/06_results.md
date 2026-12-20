# Sprint 3 measured results

This CSV predates the replacement of the bundled text sample. Re-running the suite uses the corrected sample for the fragment-count and overlap sweeps, so the recorded measurements describe the earlier input.

The CSV contains 222 recorded trials. 192 completed, 3 timed out, and 27 were skipped.

![Mean runtime rises with fragment count. Position accuracy is grouped by planted overlap.](sprint3-figures.png)

## Fragment-count sweep

| Algorithm | Largest completed count | Mean runtime at 9 fragments (ms) |
|---|---:|---:|
| Brute Force | 9 | 1195.789 |
| Greedy | 100 | 0.176 |
| Dynamic Programming | 15 | 29.246 |
| Graph-Based | 100 | 0.421 |
| Branch and Bound | 18 | 0.312 |

## Overlap sweep

| Planted overlap | Mean position accuracy | Mean selected overlap |
|---:|---:|---:|
| 4 B | 5.0% | 0.0 B |
| 8 B | 100.0% | 56.0 B |
| 16 B | 100.0% | 112.0 B |
| 32 B | 100.0% | 224.0 B |

The 4-byte condition is a threshold control. With varied data, planted 4-byte matches disappear from the matrix because matching starts at 8 bytes. A solver can therefore maximize the score even when its fragment order differs from the original.

## Gap where DP completed

| Heuristic | Matched trials | Mean gap | Largest gap |
|---|---:|---:|---:|
| Graph-Based | 27 | 0.00% | 0.00% |
| Greedy | 27 | 0.00% | 0.00% |

File-size trials pair exact solvers with 12 fragments and heuristics with 50, so a shared file size does not give these groups equivalent search workloads. Use the Experiments view to compare file sizes within a solver.

Reproduce the evidence with `python -m core.benchmark --output results/sprint3.csv` and `python report/build_experiment_figures.py`. Timings include machine-to-machine variation.
