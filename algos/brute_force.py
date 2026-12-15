"""Exhaustive Brute Force fragment reconstruction algorithm."""

from __future__ import annotations

from itertools import permutations
from typing import Any, Sequence

import contract

MAX_FRAGMENTS = 10


def solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
) -> dict[str, Any]:
    """Reconstruct fragment order by scoring every permutation and keeping the best."""
    n = len(fragments)
    if n == 0:
        return {"order": [], "nodes_explored": 0, "steps": []}
    if n > MAX_FRAGMENTS:
        return {
            "skipped": True,
            "reason": f"Brute Force handles at most {MAX_FRAGMENTS} fragments (got {n})",
            "nodes_explored": 0,
        }

    best_order: list[int] = []
    best_overlap = -1
    nodes_explored = 0

    for perm in permutations(range(n)):
        nodes_explored += 1
        overlap = 0
        for k in range(n - 1):
            overlap += W[perm[k]][perm[k + 1]]
        if overlap > best_overlap:
            best_overlap = overlap
            best_order = list(perm)

    return {
        "order": best_order,
        "nodes_explored": nodes_explored,
        "steps": contract.edges_used(best_order),
    }
