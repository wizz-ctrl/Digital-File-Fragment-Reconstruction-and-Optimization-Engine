# Digital File Fragment Reconstruction and Optimization Engine

> **Design and Analysis of Algorithms (DAA) — Group Project**  
> **Team:** Taimoor Safdar · Meerab Chaudhary · Adeenah Fatima

A modular Python engine and benchmarking suite for reconstructing shredded/fragmented digital files by solving the **Maximum-Weight Hamiltonian Path** (Shortest Common Superstring) problem over pairwise byte overlaps.

---

## Table of Contents

1. [Problem Statement](#problem-statement)
2. [Project Status](#project-status)
3. [Repository Architecture & File Ownership](#repository-architecture--file-ownership)
4. [Algorithms & Theoretical Complexity](#algorithms--theoretical-complexity)
5. [Shared Contract & Registry](#shared-contract--registry)
6. [Getting Started](#getting-started)
7. [Running Tests](#running-tests)
8. [Team Workflow & Branching Rules](#team-workflow--branching-rules)

---

## Problem Statement

Given a binary or text file, the engine splits the payload into `n` chunks where each fragment after the first repeats the last `overlap_size` bytes of its predecessor, and then randomly shuffles the fragments. Reconstructing the original file requires recovering an ordering $\pi = (\pi_0, \pi_1, \dots, \pi_{n-1})$ that maximizes total consecutive overlap:

$$\max_{\pi} \sum_{k=0}^{n-2} W[\pi_k][\pi_{k+1}]$$

where $W[i][j]$ is the length of the longest suffix of fragment $i$ matching a prefix of fragment $j$ (with $W[i][j] \ge \text{MIN\_OVERLAP} = 8$ bytes, and $W[i][i] = 0$).

This problem reduces to finding a **Maximum-Weight Hamiltonian Path** in a directed weighted graph—an NP-hard combinatorial optimization problem—allowing direct comparison between exact exponential/factorial methods and polynomial-time heuristics across runtime, peak memory, nodes explored, reconstruction accuracy, and optimality gap.

---

## Project Status

Current sprint status is tracked in [PROGRESS.md](PROGRESS.md):

- **Implemented (Sprint 1 — Shared Starter Pack & Core/Greedy Engine):**
  - `contract.py` — Shared constants, overlap/accuracy/merge helpers, `run_algo` instrumentation wrapper, fake instance/result generators, and `trusted_optimal_solve` (exhaustive exact reference up to 8 fragments).
  - `registry.py` — Dynamic core and algorithm loader with automatic `(demo)` stand-in fallbacks for unimplemented modules.
  - `core/fragmenter.py` — Seeded overlapping file fragmenter with exact `true_order` inverse-permutation tracking.
  - `core/overlap.py` — Exact $O(n^2 \cdot L)$ directed suffix-prefix overlap matrix builder (`MIN_OVERLAP = 8`).
  - `algos/greedy.py` — Global Greedy reconstruction with Union-Find cycle prevention.
  - `tests/test_sprint1.py` — Unit and end-to-end tests verifying 5- and 10-fragment reconstruction, overlap matrix correctness, disconnected chains, noise tolerance, and registry behavior.
- - **Implemented (Adeenah's deliverables):**
  - `dashboard/app.py` , Streamlit dashboard with synthetic instance generation, file upload, algorithm execution, performance graphs, comparison table, and overlap matrix.
  - `report/00_main.md` , Main project report.
  - `report/04_dashboard.md` , Dashboard implementation and documentation.
  - `Adeenah_Project_Presentation.pptx` , Project presentation slides.
- **Still Planned:**
  - Exact algorithms: `algos/brute_force.py`, `algos/dp.py` (Held-Karp), `algos/branch_bound.py`.
  - Graph-Based heuristic (`algos/graph_based.py`: nearest-neighbor walk + 2-opt segment reversal).
  - Multi-seed benchmark runner (`core/benchmark.py` -> `results/results.csv`).
  - Sample varied datasets (`data/`).

> **Note:** Until teammate modules are merged, `registry.py` automatically supplies stand-in implementations labeled `(demo)` so independent development and testing never block.

---

## Repository Architecture & File Ownership

To prevent merge conflicts, each team member edits only the files they own. Changes to `contract.py` and `registry.py` are **additive only** and require group agreement.

```text
DAA Project/
├── contract.py                  # Shared rules, helpers, run_algo, stand-ins (Shared)
├── registry.py                  # Dynamic module loader & demo fallbacks (Shared)
├── PROGRESS.md                  # Per-member live status line (Shared)
├── README.md                    # Project documentation (Adeenah / Shared)
├── core/
│   ├── __init__.py
│   ├── fragmenter.py            # Seeded file splitting + overlap prepending (Taimoor)
│   ├── overlap.py               # Pairwise suffix-prefix overlap matrix W (Taimoor)
│   └── benchmark.py             # [Sprint 2] Multi-seed CSV benchmark runner (Taimoor)
├── algos/
│   ├── __init__.py
│   ├── greedy.py                # Global Greedy + Union-Find cycle detection (Taimoor)
│   ├── graph_based.py           # [Sprint 2] Nearest-neighbor + 2-opt local search (Taimoor)
│   ├── brute_force.py           # [Sprint 1/2] Exhaustive permutation solver (Meerab)
│   ├── dp.py                    # [Sprint 2] Held-Karp bitmask DP (Meerab)
│   └── branch_bound.py          # [Sprint 2] DFS with incoming-overlap upper bound (Meerab)
├── data/                        # [Sprint 1/2] Varied prose, image, PDF test files (Meerab)
├── dashboard/                   # [Sprint 1-3] Streamlit app & charts (Adeenah)
├── report/                      # [Sprint 1-3] Modular report markdown sections (All)
└── tests/
    └── test_sprint1.py          # Sprint 1 unit & end-to-end verification tests
```

| Owner | Owned Files |
| :--- | :--- |
| **Taimoor Safdar** | `core/fragmenter.py`, `core/overlap.py`, `core/benchmark.py`, `algos/greedy.py`, `algos/graph_based.py`, `report/01_core_greedy_graph.md` |
| **Meerab Chaudhary** | `algos/brute_force.py`, `algos/dp.py`, `algos/branch_bound.py`, `data/`, `report/02_exact_algorithms.md`, `report/03_complexity.md` |
| **Adeenah Fatima** | `dashboard/`, `report/00_main.md`, `report/04_dashboard.md`, slides, `README.md` |
| **Shared (Group Agreement)** | `contract.py`, `registry.py` (additions only; never rename or remove public symbols) |

---

## Algorithms & Theoretical Complexity

| Component / Algorithm | Strategy | Time Complexity | Space Complexity | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Overlap Matrix** | Longest suffix-prefix match ($\ge 8$ bytes) | $O(n^2 \cdot L)$ | $O(n^2)$ | Implemented |
| **Greedy** | Global descending edge sort + Union-Find | $O(n^2 \log n)$ | $O(n^2)$ | Implemented |
| **Brute Force** | Exhaustive permutation search ($n \le 10$) | $O(n! \cdot n)$ | $O(n)$ | Planned |
| **Dynamic Programming** | Held-Karp bitmask DP ($n \le 18$) | $O(n^2 \cdot 2^n)$ | $O(n \cdot 2^n)$ | Planned |
| **Graph-Based** | Multi-start nearest neighbor + 2-opt local repair | $O(n^2)$ per pass | $O(n^2)$ | Planned |
| **Branch and Bound** | Best-first DFS with incoming-edge upper bound | $O(n!)$ worst case | $O(n)$ | Planned |

---

## Shared Contract & Registry

### Algorithm Contract (`algos/<name>.py`)
Algorithm files **never import each other**—each module depends only on `contract.py` (and the Python standard library) and exposes:

```python
def solve(fragments: list[bytes], W: list[list[int]]) -> dict:
    ...
```

- **Inputs:**
  - `fragments`: Shuffled `list[bytes]`.
  - `W`: `n x n` matrix where `W[i][j]` is the byte overlap from the end of fragment `i` to the start of fragment `j` (`0` on diagonal and when overlap $< 8$).
- **Return dictionary:**
  - `order` (`list[int]`, required unless skipped): Permutation of `0..n-1` representing the reconstructed fragment sequence.
  - `nodes_explored` (`int`, optional): Count of states, permutations, or candidate pairs examined.
  - `steps` (`list[tuple[int, int]]`, optional): Ordered `(u, v)` joins made during reconstruction (defaults to consecutive pairs of `order` if omitted).
  - `skipped` (`bool`, optional) & `reason` (`str`, optional): Returned when input size exceeds the algorithm's practical threshold.

### Execution Wrapper (`contract.run_algo`)
All algorithms are executed through `contract.run_algo(solve_fn, fragments, W, true_order=None, algo_name="", is_demo=False)` so timing (`time.perf_counter`), peak memory (`tracemalloc`), permutation validation, `total_overlap`, `edges_used`, `accuracy`, and `exact_match` are measured uniformly in one place.

### Dynamic Registry (`registry.py`)
- `get_algorithms()` returns all five algorithms in canonical order; missing files use `contract.fake_solve` and are flagged `is_demo=True` (`"<Name> (demo)"`).
- Existing files with syntax or runtime errors raise immediately so bugs are never masked.
- `load_instance(file_bytes, num_fragments, overlap_size, seed, noise)` uses `core/fragmenter.py` + `core/overlap.py` when `file_bytes` is provided and core modules exist, or falls back to `contract.make_fake_instance`.

---

## Getting Started

### Prerequisites
- Python **3.10+** (verified on Python 3.13)

### Installation
Install the full project dependencies (core + planned dashboard/visualization stack):

```bash
pip install streamlit pandas networkx matplotlib plotly
```

*(Note: The Sprint 1 core engine, Greedy solver, and test suite require only the Python standard library; `pandas` is used by `contract.generate_fake_results` and upcoming benchmark/dashboard modules.)*

### Quick Usage Example (Python)

```python
import contract
import registry
from core.fragmenter import fragment_file
from core.overlap import build_overlap_matrix

data = " ".join(f"chunk-{i:04d}-payload" for i in range(600)).encode("utf-8")
fragments, true_order = fragment_file(data, num_fragments=10, overlap_size=16, seed=42)
W = build_overlap_matrix(fragments)

greedy_entry = registry.get_algorithm("Greedy")
result = contract.run_algo(
    greedy_entry["solve"],
    fragments,
    W,
    true_order=true_order,
    algo_name=greedy_entry["name"],
    is_demo=greedy_entry["is_demo"],
)

reconstructed = contract.merge_fragments(fragments, result["order"], W=W)
assert reconstructed == data
```

Once `dashboard/app.py` is added in Sprint 1/2 by Adeenah, launch the dashboard from the repository root with:

```bash
streamlit run dashboard/app.py
```

---

## Running Tests

Run the Sprint 1 test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

What `tests/test_sprint1.py` verifies:
1. **Fragmenter round-trip:** Reassembling via `true_order` and `merge_fragments` reproduces exact input bytes across divisible and non-divisible file sizes.
2. **Overlap matrix accuracy:** Matches a naive $O(n^2 \cdot L^2)$ reference implementation and enforces `0` on the diagonal and `MIN_OVERLAP = 8`.
3. **End-to-end Greedy reconstruction:** Splits a >10 KB varied text file into **5** and **10** fragments, runs `algos/greedy.py` through `contract.run_algo`, merges, and confirms an exact byte-for-byte match (`accuracy == 1.0`, `exact_match == True`).
4. **Disconnected chains & noisy matrices:** Verifies Greedy produces valid full permutations on zero-overlap graphs and compares Greedy against `trusted_optimal_solve` across multiple seeds and noise levels.
5. **Contract & registry:** Validates `trusted_optimal_solve` skip bounds (`n > 8`), `RESULT_COLUMNS` schema in `generate_fake_results`, and `registry` demo fallback behavior.

---

## Team Workflow & Branching Rules

- **One branch per member** (`taimoor`, `meerab`, `adeenah`), merged into `main` at each sprint sync.
- **Never edit files owned by another member.**
- **Pull before each session** and update your single status line in [PROGRESS.md](PROGRESS.md).
- **Use stand-ins when unblocked:** If a dependency from another teammate is not yet merged, use the helpers in `contract.py` and `registry.py` and keep moving.
