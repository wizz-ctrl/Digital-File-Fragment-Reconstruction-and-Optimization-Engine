"""Overlap matrix builder for pairwise suffix-prefix byte matching."""

from __future__ import annotations

from typing import Sequence

from contract import MIN_OVERLAP


def longest_overlap(a: bytes, b: bytes, min_overlap: int = MIN_OVERLAP) -> int:
    """Return the longest L >= `min_overlap` where `a[-L:] == b[:L]`, or 0."""
    max_len = min(len(a), len(b))
    if max_len < min_overlap or max_len == 0:
        return 0

    mv_a = memoryview(a)
    mv_b = memoryview(b)

    if min_overlap <= 0:
        for length in range(max_len, 0, -1):
            if mv_a[-length:] == mv_b[:length]:
                return length
        return 0

    # Any overlap of length L >= min_overlap ends with a[-min_overlap:] at b[L-min_overlap:L].
    tail = a[-min_overlap:]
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


def build_overlap_matrix(
    fragments: Sequence[bytes],
    min_overlap: int = MIN_OVERLAP,
) -> list[list[int]]:
    """Compute the n x n directed overlap matrix W for `fragments`.

    `W[i][j]` is the longest suffix of `fragments[i]` matching a prefix of
    `fragments[j]` of length at least `min_overlap` (0 on diagonal or no match).
    """
    frag_bytes = [bytes(f) for f in fragments]
    n = len(frag_bytes)
    W = [[0] * n for _ in range(n)]

    for i in range(n):
        a = frag_bytes[i]
        for j in range(n):
            if i != j:
                W[i][j] = longest_overlap(a, frag_bytes[j], min_overlap=min_overlap)

    return W
