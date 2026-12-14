"""Shared rules, helpers, execution wrapper, and stand-ins for the DAA project.

Changes to this file should only be additive and agreed upon by the team.
Algorithm modules must only import from `contract.py`, never from each other.
"""

from __future__ import annotations

import itertools
import random
import time
import tracemalloc
from typing import Any, Callable, Sequence

MIN_OVERLAP: int = 8

ALGORITHM_NAMES: tuple[str, ...] = (
    "Brute Force",
    "Greedy",
    "Dynamic Programming",
    "Graph-Based",
    "Branch and Bound",
)

RESULT_COLUMNS: list[str] = [
    "experiment",
    "algorithm",
    "seed",
    "num_fragments",
    "file_size_bytes",
    "overlap_size",
    "time_sec",
    "peak_memory_kb",
    "total_overlap",
    "optimal_overlap",
    "gap_to_optimal",
    "nodes_explored",
    "accuracy",
    "exact_match",
    "skipped",
    "timeout",
    "skip_reason",
    "is_demo",
]


def _pair_overlap(a: bytes, b: bytes, min_overlap: int = MIN_OVERLAP) -> int:
    """Return the longest suffix of `a` matching a prefix of `b` (>= min_overlap)."""
    max_len = min(len(a), len(b))
    if max_len < min_overlap or max_len == 0:
        return 0

    if min_overlap <= 0:
        for length in range(max_len, 0, -1):
            if memoryview(a)[-length:] == memoryview(b)[:length]:
                return length
        return 0

    tail = a[-min_overlap:]
    mv_a = memoryview(a)
    mv_b = memoryview(b)
    search_end = max_len
    while search_end >= min_overlap:
        pos = b.rfind(tail, 0, search_end)
        if pos == -1:
            return 0
        length = pos + min_overlap
        if mv_a[-length:] == mv_b[:length]:
            return length
        search_end = pos + min_overlap - 1
    return 0


def total_overlap(order: Sequence[int], W: Sequence[Sequence[int]]) -> int:
    """Return the sum of overlaps along consecutive fragments in `order`."""
    if len(order) < 2:
        return 0
    return sum(int(W[order[i]][order[i + 1]]) for i in range(len(order) - 1))


def edges_used(order: Sequence[int]) -> list[tuple[int, int]]:
    """Return consecutive `(u, v)` edges along `order`."""
    if len(order) < 2:
        return []
    return [(int(order[i]), int(order[i + 1])) for i in range(len(order) - 1)]


def compute_accuracy(order: Sequence[int], true_order: Sequence[int]) -> float:
    """Return fraction of positions where `order` matches `true_order`."""
    if not true_order:
        return 1.0 if not order else 0.0
    if len(order) != len(true_order):
        return 0.0
    matches = sum(1 for a, b in zip(order, true_order) if a == b)
    return matches / len(true_order)


def adjacency_accuracy(order: Sequence[int], true_order: Sequence[int]) -> float:
    """Return fraction of consecutive pairs in `true_order` preserved in `order`."""
    if len(true_order) < 2:
        return 1.0 if list(order) == list(true_order) else 0.0
    true_pairs = set(zip(true_order, true_order[1:]))
    pred_pairs = set(zip(order, order[1:]))
    return len(true_pairs & pred_pairs) / len(true_pairs)


def exact_match(order: Sequence[int], true_order: Sequence[int]) -> bool:
    """Return True if `order` is identical to `true_order`."""
    return list(order) == list(true_order)


def merge_fragments(
    fragments: Sequence[bytes],
    order: Sequence[int],
    W: Sequence[Sequence[int]] | None = None,
    min_overlap: int = MIN_OVERLAP,
) -> bytes:
    """Reconstruct original bytes by concatenating fragments in `order` minus overlaps."""
    if not order:
        return b""

    parts: list[bytes] = [bytes(fragments[order[0]])]
    for k in range(1, len(order)):
        prev_idx = order[k - 1]
        curr_idx = order[k]
        curr_bytes = bytes(fragments[curr_idx])
        if W is not None:
            ov = int(W[prev_idx][curr_idx])
        else:
            ov = _pair_overlap(bytes(fragments[prev_idx]), curr_bytes, min_overlap=min_overlap)
        if ov < 0:
            ov = 0
        parts.append(curr_bytes[ov:])
    return b"".join(parts)


def validate_order(order: Any, num_fragments: int) -> list[int]:
    """Verify `order` is a valid permutation of `0..num_fragments - 1`."""
    if not isinstance(order, (list, tuple)):
        raise ValueError(f"Expected order to be a list or tuple, got {type(order).__name__}")
    if len(order) != num_fragments:
        raise ValueError(f"Expected order of length {num_fragments}, got {len(order)}")
    normalized = [int(x) for x in order]
    if set(normalized) != set(range(num_fragments)):
        raise ValueError("Order must contain each fragment index 0..n-1 exactly once")
    return normalized


def run_algo(
    solve_fn: Callable[[list[bytes], list[list[int]]], dict[str, Any]],
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
    true_order: Sequence[int] | None = None,
    algo_name: str = "",
    is_demo: bool = False,
) -> dict[str, Any]:
    """Execute an algorithm under the shared contract and measure time & memory."""
    frag_list = [bytes(f) for f in fragments]
    matrix = [[int(val) for val in row] for row in W]
    n = len(frag_list)

    started_trace = False
    if not tracemalloc.is_tracing():
        tracemalloc.start()
        started_trace = True

    start_time = time.perf_counter()
    try:
        raw = solve_fn(frag_list, matrix)
    finally:
        elapsed = time.perf_counter() - start_time
        if started_trace:
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        else:
            _, peak_bytes = tracemalloc.get_traced_memory()

    if not isinstance(raw, dict):
        raise ValueError(f"Algorithm {algo_name or solve_fn.__name__} must return a dict")

    peak_kb = round(peak_bytes / 1024.0, 3)

    if raw.get("skipped"):
        return {
            "algorithm": algo_name,
            "order": None,
            "total_overlap": 0,
            "nodes_explored": int(raw.get("nodes_explored", 0)),
            "steps": [],
            "edges_used": [],
            "time_sec": elapsed,
            "peak_memory_kb": peak_kb,
            "accuracy": 0.0 if true_order is not None else None,
            "exact_match": False if true_order is not None else None,
            "skipped": True,
            "skip_reason": str(raw.get("reason") or raw.get("skip_reason") or "Input too large"),
            "is_demo": bool(is_demo),
        }

    order = validate_order(raw.get("order"), n)
    ov = total_overlap(order, matrix)
    edges = edges_used(order)

    raw_steps = raw.get("steps")
    if raw_steps is None:
        steps = list(edges)
    else:
        steps = [(int(u), int(v)) for u, v in raw_steps]

    return {
        "algorithm": algo_name,
        "order": order,
        "total_overlap": ov,
        "nodes_explored": int(raw.get("nodes_explored", 0)),
        "steps": steps,
        "edges_used": edges,
        "time_sec": elapsed,
        "peak_memory_kb": peak_kb,
        "accuracy": compute_accuracy(order, true_order) if true_order is not None else None,
        "exact_match": exact_match(order, true_order) if true_order is not None else None,
        "skipped": False,
        "skip_reason": "",
        "is_demo": bool(is_demo),
    }


def make_fake_instance(
    n: int = 8,
    overlap: int = 16,
    seed: int = 42,
    noise: float = 0.0,
) -> tuple[list[bytes], list[list[int]], list[int]]:
    """Generate a synthetic fragment set, overlap matrix W, and hidden true_order.

    Higher `noise` (0.0 to 1.0) injects false-positive overlaps into W to create
    harder test cases where heuristics can diverge from the optimum.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")

    rng = random.Random(seed)
    chunk_size = max(64, overlap * 4)
    chunks = [rng.randbytes(chunk_size) for _ in range(n)]

    raw_fragments: list[bytes] = [chunks[0]]
    for k in range(1, n):
        prefix = chunks[k - 1][-overlap:] if overlap > 0 else b""
        raw_fragments.append(prefix + chunks[k])

    perm = list(range(n))
    rng.shuffle(perm)
    shuffled = [raw_fragments[p] for p in perm]

    true_order = [0] * n
    for shuffled_idx, orig_idx in enumerate(perm):
        true_order[orig_idx] = shuffled_idx

    W = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                W[i][j] = _pair_overlap(shuffled[i], shuffled[j], min_overlap=MIN_OVERLAP)

    if noise > 0.0 and n >= 3:
        clamped_noise = min(1.0, max(0.0, noise))
        true_edges = set(zip(true_order, true_order[1:]))
        candidates = [
            (i, j)
            for i in range(n)
            for j in range(n)
            if i != j and (i, j) not in true_edges
        ]
        num_false = max(1, int(len(candidates) * clamped_noise * 0.4))
        for i, j in rng.sample(candidates, min(num_false, len(candidates))):
            low = MIN_OVERLAP
            high = max(MIN_OVERLAP, overlap + 2 if clamped_noise >= 0.5 else overlap)
            W[i][j] = max(W[i][j], rng.randint(low, high))

    return shuffled, W, true_order


def fake_solve(fragments: Sequence[bytes], W: Sequence[Sequence[int]]) -> dict[str, Any]:
    """Stand-in algorithm that returns a deterministic-seed random permutation."""
    n = len(fragments)
    order = list(range(n))
    rng = random.Random(n * 1009 + sum(sum(row) for row in W))
    rng.shuffle(order)
    return {
        "order": order,
        "nodes_explored": n,
        "steps": edges_used(order),
    }


def trusted_optimal_solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
    max_n: int = 8,
) -> dict[str, Any]:
    """Slow exact reference solver (exhaustive search) for up to `max_n` fragments."""
    n = len(fragments)
    if n > max_n:
        return {
            "skipped": True,
            "reason": f"Trusted solver supports at most {max_n} fragments (got {n})",
            "nodes_explored": 0,
        }
    if n == 0:
        return {"order": [], "nodes_explored": 0, "steps": []}
    if n == 1:
        return {"order": [0], "nodes_explored": 1, "steps": []}

    best_order: tuple[int, ...] | None = None
    best_overlap = -1
    explored = 0

    for perm in itertools.permutations(range(n)):
        explored += 1
        ov = total_overlap(perm, W)
        if ov > best_overlap:
            best_overlap = ov
            best_order = perm

    assert best_order is not None
    order_list = list(best_order)
    return {
        "order": order_list,
        "nodes_explored": explored,
        "steps": edges_used(order_list),
    }


def generate_fake_results(seed: int = 42):
    """Generate stand-in experiment rows using the final CSV column schema."""
    import pandas as pd

    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    def _add_rows(experiment: str, n: int, size_bytes: int, overlap: int, s: int) -> None:
        opt_ov = max(1, (n - 1) * overlap)
        for algo in ALGORITHM_NAMES:
            skipped = (algo == "Brute Force" and n > 9) or (
                algo == "Dynamic Programming" and n > 18
            )
            if skipped:
                rows.append(
                    {
                        "experiment": experiment,
                        "algorithm": algo,
                        "seed": s,
                        "num_fragments": n,
                        "file_size_bytes": size_bytes,
                        "overlap_size": overlap,
                        "time_sec": None,
                        "peak_memory_kb": None,
                        "total_overlap": None,
                        "optimal_overlap": opt_ov if n <= 18 else None,
                        "gap_to_optimal": None,
                        "nodes_explored": 0,
                        "accuracy": None,
                        "exact_match": False,
                        "skipped": True,
                        "timeout": False,
                        "skip_reason": "Fragment count exceeds algorithm limit",
                        "is_demo": True,
                    }
                )
                continue

            is_exact = algo in ("Brute Force", "Dynamic Programming", "Branch and Bound")
            gap = 0.0 if is_exact else round(rng.uniform(0.0, 0.12), 4)
            ov = opt_ov if is_exact else int(round(opt_ov * (1.0 - gap)))
            acc = 1.0 if (is_exact and overlap >= MIN_OVERLAP) else round(rng.uniform(0.5, 1.0), 3)
            rows.append(
                {
                    "experiment": experiment,
                    "algorithm": algo,
                    "seed": s,
                    "num_fragments": n,
                    "file_size_bytes": size_bytes,
                    "overlap_size": overlap,
                    "time_sec": round(rng.uniform(0.0005, 0.25) * (n / 5.0), 6),
                    "peak_memory_kb": round(rng.uniform(4.0, 256.0), 2),
                    "total_overlap": ov,
                    "optimal_overlap": opt_ov if n <= 18 else None,
                    "gap_to_optimal": gap if n <= 18 else None,
                    "nodes_explored": n * (n if is_exact else 2),
                    "accuracy": acc,
                    "exact_match": acc == 1.0,
                    "skipped": False,
                    "timeout": False,
                    "skip_reason": "",
                    "is_demo": True,
                }
            )

    for s in (1, 2, 3):
        for n in (5, 7, 9, 12, 15, 18, 25, 50, 100):
            _add_rows("fragment_count", n, 20_480, 16, s)
        for sz in (10_240, 102_400, 1_048_576):
            _add_rows("file_size", 12, sz, 16, s)
        for ov in (4, 8, 16, 32):
            _add_rows("overlap_size", 10, 20_480, ov, s)

    return pd.DataFrame(rows, columns=RESULT_COLUMNS)
