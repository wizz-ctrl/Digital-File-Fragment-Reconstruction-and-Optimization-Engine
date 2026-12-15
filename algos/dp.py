"""Held-Karp dynamic programming fragment reconstruction algorithm."""

from __future__ import annotations

from typing import Any, Sequence

import contract

MAX_FRAGMENTS = 18


def solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
) -> dict[str, Any]:
    """Reconstruct fragment order with bitmask dynamic programming over growing paths."""
    n = len(fragments)
    if n == 0:
        return {"order": [], "nodes_explored": 0, "steps": []}
    if n > MAX_FRAGMENTS:
        return {
            "skipped": True,
            "reason": f"Dynamic Programming handles at most {MAX_FRAGMENTS} fragments (got {n})",
            "nodes_explored": 0,
        }

    size = 1 << n
    full = size - 1
    bits = [1 << i for i in range(n)]
    best = [[-1] * n for _ in range(size)]
    parent = [[-1] * n for _ in range(size)]
    for i in range(n):
        best[bits[i]][i] = 0

    nodes_explored = 0
    for mask in range(1, size):
        row = best[mask]
        for last, value in enumerate(row):
            if value < 0:
                continue
            nodes_explored += 1
            weights = W[last]
            for nxt, bit in enumerate(bits):
                if mask & bit:
                    continue
                new_mask = mask | bit
                candidate = value + weights[nxt]
                if candidate > best[new_mask][nxt]:
                    best[new_mask][nxt] = candidate
                    parent[new_mask][nxt] = last

    end = max(range(n), key=lambda i: best[full][i])
    order: list[int] = []
    mask, last = full, end
    while last != -1:
        order.append(last)
        previous = parent[mask][last]
        mask ^= bits[last]
        last = previous
    order.reverse()

    return {
        "order": order,
        "nodes_explored": nodes_explored,
        "steps": contract.edges_used(order),
    }
