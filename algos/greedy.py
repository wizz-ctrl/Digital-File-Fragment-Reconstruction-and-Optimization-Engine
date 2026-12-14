"""Global Greedy fragment reconstruction algorithm using Union-Find."""

from __future__ import annotations

from typing import Any, Sequence

import contract  # noqa: F401 - algorithms only depend on contract.py


class _UnionFind:
    """Disjoint-set structure with path compression and union by rank."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1


def solve(
    fragments: Sequence[bytes],
    W: Sequence[Sequence[int]],
) -> dict[str, Any]:
    """Reconstruct fragment order by greedily accepting heaviest non-cyclic overlaps."""
    n = len(fragments)
    if n == 0:
        return {"order": [], "nodes_explored": 0, "steps": []}
    if n == 1:
        return {"order": [0], "nodes_explored": 0, "steps": []}

    pairs: list[tuple[int, int, int]] = [
        (int(W[i][j]), i, j)
        for i in range(n)
        for j in range(n)
        if i != j and W[i][j] > 0
    ]
    # Sort descending by overlap; deterministic tie-breaking on (i, j).
    pairs.sort(key=lambda item: (-item[0], item[1], item[2]))

    next_node = [-1] * n
    prev_node = [-1] * n
    uf = _UnionFind(n)

    steps: list[tuple[int, int]] = []
    nodes_explored = 0
    joins = 0

    for _, i, j in pairs:
        nodes_explored += 1
        if next_node[i] == -1 and prev_node[j] == -1 and uf.find(i) != uf.find(j):
            next_node[i] = j
            prev_node[j] = i
            uf.union(i, j)
            steps.append((i, j))
            joins += 1
            if joins == n - 1:
                break

    order: list[int] = []
    for head in range(n):
        if prev_node[head] == -1:
            curr = head
            while curr != -1:
                order.append(curr)
                curr = next_node[curr]

    return {
        "order": order,
        "nodes_explored": nodes_explored,
        "steps": steps,
    }
