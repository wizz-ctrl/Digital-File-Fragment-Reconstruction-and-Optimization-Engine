# Fragment matching and heuristic solvers

## Fragmentation and matching

The fragmenter divides the payload into nearly equal chunks, prepends bytes from the preceding chunk, and shuffles the fragments with a seeded generator. The inverse permutation records the original order. The matcher searches for the longest suffix of one fragment equal to the prefix of another, with a minimum of eight bytes. Each ordered pair has its own weight. The diagonal is zero.

The synthetic generator can add false weights to the matrix to test the solvers. File Forge uses the noisy matrix for scoring and checks the actual bytes separately when exporting a noisy reconstruction.

## Greedy

Sort positive directed edges by decreasing weight. Accept an edge only if its source has no successor, its destination has no predecessor, and the fragments belong to different chains. A disjoint-set structure detects cycles. Walk the resulting chains to recover the order. The solver records accepted joins in execution order for replay.

## Graph-Based

Try a nearest-neighbor path from each starting fragment. Keep the best path, then reverse segments whenever doing so increases the total directed overlap. The improvement pass accounts for both altered boundary edges and the reversal of every internal edge. Stop when a pass finds no improvement. The replay illustrates the final path returned by the solver.

Greedy chooses edges globally and may form several chains. Graph-Based builds a path from a starting point and revises it locally. Both may miss the global optimum.

## Experiment design

Run `python -m core.benchmark --output results/sprint3.csv` from the repository root. The suite runs seeds 1, 2, and 3. It varies fragment count from 5 to 100, file size from 10 KiB to 1 MiB, and planted overlap from 4 to 32 bytes at eight fragments. The file-size sweep holds the fragment count at 12 for exact solvers and 50 for heuristics to make the larger files practical. Compare file sizes within an algorithm under that design.

Each comparison uses the same shuffled fragments for a given setting and seed. Exact solvers run in isolated processes with the configured timeout. The CSV records skipped and timed-out rows explicitly. A heuristic gap is the difference between exact and heuristic overlap divided by the exact score. The interface reports the gap only when a matching DP run completed. A zero optimum gives a zero score gap, even if the order is wrong.
