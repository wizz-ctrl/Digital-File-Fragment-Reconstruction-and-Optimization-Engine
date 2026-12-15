"""Branch and Bound fragment reconstruction algorithm with depth-first search."""

from __future__ import annotations

from typing import Any, Sequence

import contract

MAX_FRAGMENTS = 18


def _nearest_neighbor_start(W: Sequence[Sequence[int]], n: int) -> tuple[list[int], int]:
    """Return the best nearest-neighbor path over all start fragments and its total overlap."""
    best_order: list[int] = []
    best_total = -1
    for start in range(n):
        visited = [False] * n
        visited[start] = True
        order = [start]
        total = 0
        current = start
        for _ in range(n - 1):
            row = W[current]
            nxt = -1
            nxt_weight = -1
            for candidate in range(n):
                if not visited[candidate] and row[candidate] > nxt_weight:
                    nxt_weight = row[candidate]
                    nxt = candidate
            visited[nxt] = True
            order.append(nxt)
            total += nxt_weight
            current = nxt
        if total > best_total:
            best_total = total
            best_order = order
    return best_order, best_total


def solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
) -> dict[str, Any]:
    """Reconstruct fragment order with depth-first search and an incoming-overlap bound."""
    n = len(fragments)
    if n == 0:
        return {"order": [], "nodes_explored": 0, "nodes_cut": 0, "steps": []}
    if n > MAX_FRAGMENTS:
        return {
            "skipped": True,
            "reason": f"Branch and Bound handles at most {MAX_FRAGMENTS} fragments (got {n})",
            "nodes_explored": 0,
        }

    best_incoming = [0] * n
    for j in range(n):
        heaviest = 0
        for i in range(n):
            if i != j and W[i][j] > heaviest:
                heaviest = W[i][j]
        best_incoming[j] = heaviest

    start_order, start_total = _nearest_neighbor_start(W, n)
    best_order = list(start_order)
    best_total = start_total
    nodes_explored = 0
    nodes_cut = 0
    visited = [False] * n
    path: list[int] = []

    def dfs(last: int, total: int) -> None:
        """Extend the path depth first, cut branches whose bound cannot beat the best."""
        nonlocal best_total, best_order, nodes_explored, nodes_cut
        if len(path) == n:
            nodes_explored += 1
            if total > best_total:
                best_total = total
                best_order = path.copy()
            return
        bound = total
        for j in range(n):
            if not visited[j]:
                bound += best_incoming[j]
        if bound <= best_total:
            nodes_cut += 1
            return
        nodes_explored += 1
        weights = W[last]
        candidates = [j for j in range(n) if not visited[j]]
        candidates.sort(key=lambda j: weights[j], reverse=True)
        for j in candidates:
            visited[j] = True
            path.append(j)
            dfs(j, total + weights[j])
            path.pop()
            visited[j] = False

    for start in range(n):
        visited[start] = True
        path.append(start)
        dfs(start, 0)
        path.pop()
        visited[start] = False

    return {
        "order": best_order,
        "nodes_explored": nodes_explored,
        "nodes_cut": nodes_cut,
        "steps": contract.edges_used(best_order),
    }
