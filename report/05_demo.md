# Five-minute demo and viva

| Time | Presenter | What to demonstrate |
|---|---|---|
| 0:00–0:45 | Taimoor | Open File Forge. Choose the text sample, 8 fragments, 16-byte overlap, seed 42, and all five solvers. Explain where repeated bytes come from. |
| 0:45–1:40 | Adeenah | Select Forge file. Compare the original, shuffled, and reconstructed strips. Pick Greedy in the graph, move the overlap filter, and replay its accepted joins. Compare Greedy and DP side by side. |
| 1:40–2:45 | Meerab | Show the runtime, peak memory, overlap, accuracy, and exact-order columns. Explain why exact solvers can return different orders with the same score. |
| 2:45–3:45 | Taimoor | Switch to a synthetic instance with 50 fragments, 16-byte overlap, and 35% noise. The available solvers are Greedy and Graph-Based. Discuss the accuracy and overlap of the new run. |
| 3:45–5:00 | Adeenah and Meerab | Open Benchmarks. Show scaling, the overlap sweep, the heuristic gap where DP finished, then the Complexity view. Close with the limits of noise, ambiguous overlaps, and exponential search. |

## Viva

- **Why is the problem hard?** Each fragment is a vertex and each ordered overlap is a weighted edge. The objective requires one path through every vertex while maximizing the sum. Permutations grow factorially.
- **Why can Greedy fail?** The best local edge can use a predecessor or successor needed by two better edges in the final path. A cycle would also make the selected edges unusable as one path.
- **Why is the Branch and Bound bound safe?** Give every unvisited fragment its largest possible incoming weight while ignoring conflicts. This can overestimate the value of a completion, which makes pruning safe when the bound cannot beat the incumbent.
- **What is the DP recurrence?** Let DP[S,j] be the best weight of a path visiting exactly S and ending at j. Extend it to DP[S ∪ {k},k] with DP[S,j] + W[j,k] for k outside S. Initialize singleton states to zero.
- **Why can high overlap coexist with low accuracy?** Overlap scores adjacent edges. Accuracy compares absolute positions with the recorded original order. Different paths can tie, especially with short, repeated, or noisy overlaps.

The team should run the live rehearsal together and confirm the demo settings on the presentation machine.
