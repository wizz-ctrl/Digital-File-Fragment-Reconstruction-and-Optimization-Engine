"""File fragmenter that splits bytes into overlapping shuffled pieces."""

from __future__ import annotations

import random


def fragment_file(
    data: bytes | bytearray,
    num_fragments: int,
    overlap_size: int,
    seed: int = 42,
) -> tuple[list[bytes], list[int]]:
    """Split `data` into `num_fragments` overlapping pieces and shuffle them.

    Each fragment (after the first) repeats the last `overlap_size` bytes of the
    preceding chunk. Returns `(shuffled_fragments, true_order)` such that
    `[shuffled_fragments[i] for i in true_order]` restores the original order
    and merging recovers the exact original `data`.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError(f"data must be bytes or bytearray, got {type(data).__name__}")
    raw_bytes = bytes(data)

    if num_fragments < 1:
        raise ValueError(f"num_fragments must be >= 1, got {num_fragments}")
    if overlap_size < 0:
        raise ValueError(f"overlap_size must be >= 0, got {overlap_size}")
    if len(raw_bytes) < num_fragments:
        raise ValueError(
            f"File is too small ({len(raw_bytes)} bytes) for {num_fragments} fragments"
        )

    base_size, remainder = divmod(len(raw_bytes), num_fragments)
    chunks: list[bytes] = []
    offset = 0
    for idx in range(num_fragments):
        size = base_size + (1 if idx < remainder else 0)
        chunks.append(raw_bytes[offset : offset + size])
        offset += size

    if num_fragments > 1 and overlap_size > 0:
        min_prev_len = min(len(c) for c in chunks[:-1])
        if overlap_size > min_prev_len:
            raise ValueError(
                f"overlap_size ({overlap_size}) exceeds chunk size ({min_prev_len}); "
                "use a larger file, fewer fragments, or smaller overlap_size"
            )

    ordered_fragments: list[bytes] = [chunks[0]]
    for idx in range(1, num_fragments):
        overlap_prefix = chunks[idx - 1][-overlap_size:] if overlap_size > 0 else b""
        ordered_fragments.append(overlap_prefix + chunks[idx])

    perm = list(range(num_fragments))
    rng = random.Random(seed)
    rng.shuffle(perm)

    shuffled_fragments = [ordered_fragments[orig_idx] for orig_idx in perm]

    true_order = [0] * num_fragments
    for shuffled_idx, orig_idx in enumerate(perm):
        true_order[orig_idx] = shuffled_idx

    return shuffled_fragments, true_order
