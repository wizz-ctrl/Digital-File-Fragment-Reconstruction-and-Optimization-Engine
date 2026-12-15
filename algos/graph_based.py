"""Graph-Based heuristic: multi-start nearest-neighbor walk + 2-opt local repair."""

from __future__ import annotations

from typing import Any, Sequence

import contract


def _nearest_neighbor_best(W: Sequence[Sequence[int]], n: int) -> tuple[list[int], int, int]:
    """Try every start vertex, greedily follow heaviest outgoing edge, return best walk."""
    best_path: list[int] = []
    best_total = -1
    explored = 0

    for start in range(n):
        visited = [False] * n
        visited[start] = True
        path = [start]
        total = 0
        curr = start

        for _ in range(n - 1):
            row = W[curr]
            best_next = -1
            best_weight = -1
            for cand in range(n):
                if not visited[cand]:
                    explored += 1
                    w = int(row[cand])
                    if w > best_weight:
                        best_weight = w
                        best_next = cand
            visited[best_next] = True
            path.append(best_next)
            total += best_weight
            curr = best_next

        if total > best_total:
            best_total = total
            best_path = path

    return best_path, best_total, explored


def _build_prefix_sums(
    path: Sequence[int],
    W: Sequence[Sequence[int]],
) -> tuple[list[int], list[int]]:
    """Precompute forward and reverse edge-weight prefix sums along `path`."""
    n = len(path)
    fwd = [0] * n
    rev = [0] * n
    for k in range(n - 1):
        u = path[k]
        v = path[k + 1]
        fwd[k + 1] = fwd[k] + int(W[u][v])
        rev[k + 1] = rev[k] + int(W[v][u])
    return fwd, rev


def solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
) -> dict[str, Any]:
    """Reconstruct fragment order using nearest-neighbor construction and 2-opt repair."""
    n = len(fragments)
    if n == 0:
        return {"order": [], "nodes_explored": 0, "steps": []}
    if n == 1:
        return {"order": [0], "nodes_explored": 0, "steps": []}

    path, best_total, explored = _nearest_neighbor_best(W, n)

    improved = True
    while improved:
        improved = False
        fwd, rev = _build_prefix_sums(path, W)
        for left in range(n - 1):
            u_prev = path[left - 1] if left > 0 else -1
            prefix_val = fwd[left - 1] if left > 0 else 0
            node_left = path[left]

            for right in range(left + 1, n):
                explored += 1
                node_right = path[right]

                new_total = prefix_val
                if left > 0:
                    new_total += int(W[u_prev][node_right])
                new_total += rev[right] - rev[left]
                if right < n - 1:
                    u_next = path[right + 1]
                    new_total += int(W[node_left][u_next])
                    new_total += fwd[n - 1] - fwd[right + 1]

                if new_total > best_total:
                    path[left : right + 1] = reversed(path[left : right + 1])
                    best_total = new_total
                    improved = True
                    # Refresh prefix sums immediately so subsequent pairs in this pass stay exact.
                    fwd, rev = _build_prefix_sums(path, W)
                    u_prev = path[left - 1] if left > 0 else -1
                    prefix_val = fwd[left - 1] if left > 0 else 0
                    node_left = path[left]

    return {
        "order": path,
        "nodes_explored": explored,
        "steps": contract.edges_used(path),
    }
