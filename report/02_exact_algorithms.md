# Exact Algorithms for Fragment Reconstruction

## 1. Scope

This report documents the three exact solvers of the reconstruction engine: Brute Force (`algos/brute_force.py`), dynamic programming (`algos/dp.py`), and Branch and Bound (`algos/branch_bound.py`). All three address the maximum-overlap ordering problem defined in `report/00_main.md`: find the permutation \(\pi\) of fragment indices that maximizes \(\sum_{k} W[\pi_k][\pi_{k+1}]\), which is a maximum-weight Hamiltonian path on the directed overlap graph.

Each solver receives the same fragments and overlap matrix and returns its ordering through `contract.run_algo`, so runtime, memory, node counts, and overlap are measured under identical conditions. `registry.py` exposes all three as real algorithm entries, and the test suite asserts that none of them falls back to a demo stand-in. The complexity analysis and scaling measurements are collected in `report/03_complexity.md`.

## 2. Brute Force

`algos/brute_force.py` enumerates every permutation of the fragment indices, scores each ordering as the sum of consecutive overlaps, and keeps the best ordering found. The search is exhaustive, so the result is optimal by construction, and `nodes_explored` always equals \(n!\), a property the test suite asserts directly.

The solver carries no state beyond the current best ordering, so its extra memory is the smallest of the three. Because \(n!\) grows without bound, the solver refuses inputs with more than 10 fragments and returns a skipped result with an explanatory reason, as the project guide requires. At the cap the solver still completes \(10! = 3{,}628{,}800\) orderings, which took about two seconds per instance on the development machine used for this report.

## 3. Dynamic Programming

`algos/dp.py` applies the Held-Karp bitmask technique to the Hamiltonian path formulation. The state `best[mask][last]` stores the maximum total overlap of a path that visits exactly the fragments in `mask` and ends at fragment `last`:

\[
best[\{v\}][v] = 0, \qquad best[mask \cup \{j\}][j] = \max_{last \in mask}\big(best[mask][last] + W[last][j]\big)
\]

A parallel `parent` table records the predecessor chosen for each state, and the final ordering is recovered by walking the parent links back from the best full-mask state. The solver fills exactly \(n \cdot 2^{n-1}\) reachable states, which the tests assert as an invariant, and each state scans \(O(n)\) candidate extensions. The cap is 18 fragments, because the two state tables stop being a reasonable use of memory beyond that size (see `report/03_complexity.md`).

## 4. Branch and Bound

`algos/branch_bound.py` searches the same tree depth first, but avoids visiting most of it. Three mechanisms work together:

- **Nearest-neighbour seed:** the solver first builds a greedy nearest-neighbour path from every possible starting fragment and keeps the best of the \(n\) walks. This gives an immediate solution that every later branch must beat.
- **Incoming-overlap upper bound:** for the path under construction, the bound adds the accumulated overlap to \(\sum best\_incoming[j]\) over all unvisited fragments \(j\), where \(best\_incoming[j]\) is the heaviest edge from any fragment into \(j\). No completion of the path can exceed this bound, so a branch is cut as soon as the bound does not beat the best known total.
- **Heaviest-edge-first expansion:** candidate extensions are visited in decreasing order of overlap weight, so strong paths are completed early and raise the pruning threshold quickly.

The solver reports both `nodes_explored` (nodes whose children were generated) and `nodes_cut` (branches pruned by the bound). The cap is 18 fragments, matching the dynamic programming solver.

## 5. Correctness verification

`tests/test_exact.py` verifies the three solvers on several levels:

- **Trusted reference:** each solver is compared against `contract.trusted_optimal_solve` on 20 generated instances (10 seeds, noise levels 0.0 and 0.5, fragment counts 5 to 8). The returned `total_overlap` must be identical in every case.
- **Cross checks at larger sizes:** dynamic programming is compared against Brute Force at \(n = 9\) and \(n = 10\); Branch and Bound is compared against dynamic programming at \(n = 12\) and \(n = 15\), sizes where Brute Force is no longer available.
- **Three-way agreement:** on 10 additional random instances all three solvers must return one and the same `total_overlap`.
- **End-to-end reconstruction:** a 15,000-byte generated text is fragmented, reordered, and merged back through `contract.merge_fragments`; each exact solver must recover the original order with accuracy 1.0 and reproduce the source bytes exactly.
- **Edge cases and registration:** a zero-overlap matrix, the skip behaviour above each cap, and the registry entries for all three algorithms.

The full suite currently runs 24 tests, all passing.

## 6. Measured results on the sample data files

The three files in `data/` were fragmented with `core.fragmenter.fragment_file` using an overlap of 16 bytes (seed 42) and solved by all three algorithms. Runtimes are measured by `contract.run_algo` and include the memory-tracing overhead of the wrapper; node counts are machine independent.

| File | Fragments | Optimal overlap | Brute Force | Dynamic Programming | Branch and Bound |
|---|---|---|---|---|---|
| `sample_text.txt` (20,132 B) | 10 | 144 | 3,628,800 nodes, 7.0 s | 5,120 nodes, 0.04 s | 0 explored, 10 cut |
| `sample_image.jpg` (51,914 B) | 10 | 144 | 3,628,800 nodes, 7.3 s | 5,120 nodes, 0.04 s | 0 explored, 10 cut |
| `sample_document.pdf` (12,765 B) | 8 | 112 | 40,320 nodes, 0.07 s | 1,024 nodes, 0.004 s | 0 explored, 8 cut |

For every file the three solvers returned the same optimal total overlap, the recovered order matched the original with accuracy 1.0, and `contract.merge_fragments` reproduced the source file byte for byte. The zero node count of Branch and Bound is expected behaviour: the nearest-neighbour seed already found the optimal path, so every root branch was pruned by the incoming-overlap bound before expansion. Instances where the bound is less decisive are analysed in `report/03_complexity.md`.

## 7. Limitations

- Two different orderings can share the same optimal total overlap when the overlap matrix contains ties. The verification therefore compares `total_overlap` values across solvers, as the project guide requires, and does not assume identical orderings.
- All three solvers are exact but capped: Brute Force above 10 fragments, the other two above 18. Larger inputs belong to the heuristic solvers.
- Runtimes depend on hardware and Python version; node counts are the machine-independent basis of comparison.
- The measured instances use the planted-overlap generator and the sample files in `data/`; results on arbitrarily corrupted real-world fragments are not covered by this report.
