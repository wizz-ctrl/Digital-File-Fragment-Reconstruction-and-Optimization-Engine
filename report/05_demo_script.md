# Five-Minute Demo Script

Owner: Meerab · Sprint 3 · rehearsed once with the group before submission.

The demo runs in two layers: this script drives the talking sequence, and
`scripts/demo_walkthrough.py` performs the same steps in a console so the demo
still works if the dashboard or projector fails. Total time: about 5 minutes.

## Before the demo

```bash
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m unittest discover -s tests -v
python -m web.server
```

Open File Forge at `http://127.0.0.1:8000/`. Have [the viva Q&A](05_demo.md#viva) open in a second tab in case the examiner
asks questions mid-demo.

## Timeline

### 0:00 - 0:45 · The file and the problem

Show `data/sample_text.txt` (about 21 KB of varied prose). Say: we take a real
file, shred it into overlapping fragments, shuffle them, and let algorithms
fight to rebuild it. The measure of success is total overlap along the
reconstruction and byte-exact recovery of the original file. Mention that the
problem is the Shortest Common Superstring problem, equivalent to a
maximum-weight Hamiltonian path, which is NP-hard - that is why we compare five
algorithms instead of one.

### 0:45 - 1:30 · Fragmenting and the overlap matrix

In the File Forge workspace pick the sample file, 8 fragments, overlap 16, seed
42, tick all five algorithms, press Run. Point at the three fragment strips:
original, shuffled, reconstructed; the colour gradient shows true position, so
a correct reconstruction looks smooth and a wrong one looks mixed. Point at the
overlap matrix heatmap: row = "from" fragment, column = "to" fragment; the
planted overlaps of 16 bytes form one bright cell per join.

### 1:30 - 2:30 · All five algorithms at 8 fragments

Read the results table aloud in this order: Brute Force (40,320 permutations,
slowest), Greedy (fastest, optimal here), Dynamic Programming (1,024 states,
optimal), Graph-Based (nearest-neighbour walk plus 2-opt repair, optimal),
Branch and Bound (near-zero nodes explored because the nearest-neighbour seed
is already optimal and the incoming-overlap bound prunes everything else).
Emphasise: all three exact algorithms agree with each other and recover the
file byte for byte.

### 2:30 - 3:30 · Replay and graph view

Open the step-replay slider on Greedy: each step joins two chains, exactly the
`steps` list the algorithm returns. Then the graph view: fragments as nodes,
edge thickness = overlap, the chosen path highlighted against light-gray
competition edges, and the minimum-overlap slider cleaning up the picture.
This is the clearest way to explain the difference between Greedy (picks the
best edges globally) and Graph-Based (builds one path and repairs it locally).

### 3:30 - 4:15 · The charts and the experiment story

Switch to the experiments tab and show runtime vs fragment count (log scale):
Brute Force explodes factorially, DP grows exponentially but gently, the
heuristics stay flat. Then nodes explored: Brute Force's n! dwarfing Branch and
Bound's pruned tree. State the verification result: 50 random instances, three
exact algorithms agreeing on every one, evidence committed under `results/`.

### 4:15 - 5:00 · Where heuristics are the only option

Run the same file at 50 fragments: Brute Force, DP and Branch and Bound return
labelled skip messages (caps of 10 and 18), only Greedy and Graph-Based finish.
On the committed sample this is a strong moment: Greedy misplaces most
fragments (0.36 position accuracy on the walkthrough instance) while
Graph-Based repairs the path to 1.0 - heuristics are necessary, and their gap
to optimal is exactly what our benchmark measures. Close with the complexity
table from the report.

## Console fallback

```bash
python scripts/demo_walkthrough.py
```

prints the same seven steps with live numbers: file preview, shuffled
positions, the W matrix, the five-algorithm comparison table, Greedy's chain
replay, the byte-exact merge check, and the 50-fragment case with the exact
solvers refusing politely.

## Known demo risks

- Start File Forge and load the page before the audience
  arrives.
- Brute Force at 10 fragments takes seconds per run; keep demo sizes at 8 or
  below while interactive.
- If asked to change a slider mid-demo, say the accuracy may legitimately drop
  at small overlap sizes - short overlaps create false matches; that is a
  measured finding in the report, not a bug.
