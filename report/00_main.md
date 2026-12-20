# Digital File Fragment Reconstruction and Optimization Engine

## 1. Introduction

Digital files may become difficult to recover when their contents are divided into fragments and the fragments lose their original order. This project studies the reconstruction of a file from shuffled byte fragments by modelling the relationships between fragments as a directed, weighted graph. The objective is to recover an ordering that maximizes the total overlap between consecutive fragments.

The project is designed as a comparative study of exact algorithms and heuristics. It evaluates not only whether a solver finds the original order, but also the computational resources required to produce its result.

## 2. Problem definition

Let the shuffled input contain \(n\) fragments. For two distinct fragments \(i\) and \(j\), let \(W[i][j]\) be the length of the longest suffix of fragment \(i\) that matches a prefix of fragment \(j\). Matches shorter than the shared minimum overlap threshold of 8 bytes are treated as zero. The diagonal entries are also zero.

The reconstruction objective is:

\[
\max_{\pi}\sum_{k=0}^{n-2}W[\pi_k][\pi_{k+1}]
\]

where \(\pi\) is a permutation of all fragment indices. This is a maximum-weight Hamiltonian path problem on a directed graph. The problem is computationally difficult in the general case, which motivates comparing exhaustive search, dynamic programming, branch and bound, and heuristic approaches.

## 3. System workflow

The engine follows a common pipeline:

1. **Input:** accept file bytes or generate a controlled synthetic instance.
2. **Fragmentation:** divide the payload into fragments with configured overlap and shuffle their order.
3. **Overlap calculation:** compute the directed pairwise suffix-prefix overlap matrix.
4. **Algorithm execution:** pass the same fragments and overlap matrix to each available solver through the shared contract.
5. **Measurement:** record runtime, peak traced memory, total overlap, explored nodes, reconstruction accuracy, and exact-match status.
6. **Reconstruction:** merge fragments in the order returned by each solver, removing the corresponding overlap.
7. **Comparison:** present the results in a Streamlit dashboard and export the experiment table.

The original order is retained by the experiment harness only for evaluation. It is not passed to the algorithm as a solving hint.

## 4. Algorithms under comparison

The repository defines five algorithm entries:

- **Brute Force:** examines permutations to find the maximum-overlap path. It provides an exact baseline for small instances, but factorial growth makes it impractical as the number of fragments increases.
- **Greedy:** selects high-weight directed edges while preventing cycles and enforcing path constraints. It is efficient, but a locally attractive edge may prevent a globally optimal path.
- **Dynamic Programming:** the planned Held-Karp bitmask approach stores the best path value for subsets of vertices and ending vertices. Its time complexity is \(O(n^2 2^n)\), with \(O(n2^n)\) space.
- **Graph-Based:** the planned heuristic combines nearest-neighbour construction with 2-opt local improvement. It aims to obtain useful paths without exhaustive enumeration.
- **Branch and Bound:** explores candidate paths while pruning branches whose upper bound cannot beat the best known solution. Its worst-case behaviour remains factorial, although pruning may reduce practical exploration.

The dashboard reads the available algorithm implementations through `registry.py`. If a module is missing, the registry may return a demo stand-in. Such output is labelled and must not be interpreted as a genuine result for that algorithm.

## 5. Evaluation measures

The shared execution wrapper provides consistent measurements:

| Measure | Meaning |
|---|---|
| Runtime | Wall-clock time for the solver call |
| Peak memory | Peak Python memory traced during the solver call |
| Total overlap | Sum of selected overlaps along the returned path |
| Optimal overlap / gap | Comparison against an exact reference where one is available |
| Nodes explored | Search states, permutations, or candidates examined, as defined by the solver |
| Accuracy | Fraction of positions matching the known original order |
| Exact match | Whether the complete returned order matches the original order |

Accuracy and exact match require a known original order, so they are available for controlled generated instances. For arbitrary real-world fragments with no known reference order, these measures should be shown as unavailable rather than fabricated. A high total overlap is useful, but does not by itself prove that the original file has been recovered.

## 6. Dashboard

The Streamlit dashboard provides a single interface for running and inspecting experiments. Users can upload a file or generate a synthetic instance, configure the number of fragments, overlap size, random seed, and synthetic noise, and run all registered algorithms on the same instance.

The results table compares runtime, memory, overlap, explored nodes, accuracy, and exact-match status. Charts make differences easier to inspect. The overlap matrix exposes the pairwise relationships used by the solvers. When an algorithm returns a valid order, the dashboard makes the reconstructed bytes available for download. Experiment results can also be exported as CSV.

The interface explicitly identifies demo stand-ins. This prevents placeholder output from being confused with the performance of a completed algorithm.

## 7. Limitations and considerations

- The maximum-overlap objective is a model of reconstruction. Repeated byte sequences can create ambiguous or misleading overlaps.
- The current fragment-generation process creates controlled overlap relationships. Performance on these instances should not automatically be generalized to every form of file corruption or fragmentation.
- Exact methods become expensive as fragment count grows. Practical thresholds should be documented and enforced by each solver.
- Runtime and memory depend on hardware, Python version, input size, and experiment configuration. Fair comparisons require identical instances and repeated runs.
- A solver may return a high-overlap path without reproducing the original byte sequence. The reconstructed file should be checked against the original whenever ground truth is available.
- Demo fallback entries are placeholders and must be excluded from algorithmic conclusions.

## 8. Conclusion

This project provides a shared framework for studying the trade-off between solution quality and computational cost in digital fragment reconstruction. The common overlap matrix, solver contract, and measurement wrapper make algorithm comparisons consistent. The dashboard turns these measurements into an inspectable experiment, while the report explains the underlying optimization problem and the meaning of the evaluation metrics.

The three exact solvers agreed on all 50 seeded verification cases. Both heuristics finished at 100 fragments and matched the optimal overlap wherever a comparable DP run completed in the controlled sweeps. With 4 planted bytes, mean position accuracy fell to 5% because the matcher recognized no edges. These results describe the chosen inputs and time limit.

## 9. Final experiment and verification evidence

- [Core engine, Greedy, Graph-Based, and experiment protocol](01_core_greedy_graph.md)
- [Exact solver designs and correctness](02_exact_algorithms.md)
- [Complexity, measured scaling, and trade-offs](03_complexity.md)
- [Dashboard and interpretation](04_dashboard.md)
- [Demo and viva](05_demo.md)
- [Meerab's detailed walkthrough](05_demo_script.md) and [exact-solver verification evidence](../results/verification_evidence.txt)
- [Measured results, charts, and gap analysis](06_results.md)
- [Per-trial benchmark CSV](../results/sprint3.csv) and [50-case exact-solver agreement](../results/exact-verification.csv)
