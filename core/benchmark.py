"""Benchmark runner for executing all registered algorithms across experiment sweeps."""

from __future__ import annotations

import importlib
import argparse
import multiprocessing
import queue as queue_mod
import random
import sys
from pathlib import Path
from typing import Any, Sequence

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract
import registry
from core.fragmenter import fragment_file
from core.overlap import build_overlap_matrix

EXACT_ALGORITHMS = frozenset({"Brute Force", "Dynamic Programming", "Branch and Bound"})


def make_varied_payload(size_bytes: int, seed: int = 2026) -> bytes:
    """Generate varied, non-repetitive prose-like bytes of exactly `size_bytes`."""
    if size_bytes < 1:
        raise ValueError(f"size_bytes must be >= 1, got {size_bytes}")

    rng = random.Random(seed)
    words = [
        "algorithm", "fragment", "overlap", "matrix", "hamiltonian", "superstring",
        "greedy", "graph", "dynamic", "branch", "bound", "memory", "runtime",
        "benchmark", "reconstruction", "payload", "stream", "byte", "sequence",
        "path", "edge", "vertex", "cycle", "chain", "optimize", "verify",
    ]
    parts: list[str] = []
    total = 0
    idx = 0
    while total < size_bytes:
        token = f"{rng.choice(words)}-{idx:06d}-{rng.randint(100, 999)} "
        parts.append(token)
        total += len(token)
        idx += 1
    return "".join(parts).encode("utf-8")[:size_bytes]


def _default_source_bytes(min_bytes: int = 20_480) -> bytes:
    """Load `data/sample_text.txt` if large enough, else generate varied bytes."""
    sample_path = ROOT_DIR / "data" / "sample_text.txt"
    if sample_path.is_file():
        raw = sample_path.read_bytes()
        if len(raw) >= min_bytes:
            return raw
    return make_varied_payload(min_bytes)


def _subprocess_worker(
    module_name: str,
    fragments: list[bytes],
    W: list[list[int]],
    true_order: list[int],
    algo_name: str,
    is_demo: bool,
    out_queue: multiprocessing.Queue,
) -> None:
    """Top-level worker process entry point (Windows spawn-compatible)."""
    try:
        if str(ROOT_DIR) not in sys.path:
            sys.path.insert(0, str(ROOT_DIR))
        mod = importlib.import_module(module_name)
        result = contract.run_algo(
            mod.solve,
            fragments,
            W,
            true_order=true_order,
            algo_name=algo_name,
            is_demo=is_demo,
        )
        out_queue.put(("ok", result))
    except Exception as exc:  # pragma: no cover - defensive error propagation
        out_queue.put(("error", f"{type(exc).__name__}: {exc}"))


def _run_with_optional_timeout(
    entry: dict[str, Any],
    fragments: list[bytes],
    W: list[list[int]],
    true_order: list[int],
    timeout_sec: float | None,
    use_subprocess: bool,
) -> dict[str, Any]:
    """Run one solver directly or in a separate process with timeout protection."""
    algo_name = entry["name"]
    is_demo = bool(entry.get("is_demo", False))

    if not use_subprocess or timeout_sec is None or "module" not in entry:
        return contract.run_algo(
            entry["solve"],
            fragments,
            W,
            true_order=true_order,
            algo_name=algo_name,
            is_demo=is_demo,
        )

    ctx = multiprocessing.get_context("spawn")
    out_queue = ctx.Queue()
    proc = ctx.Process(
        target=_subprocess_worker,
        args=(entry["module"], fragments, W, true_order, algo_name, is_demo, out_queue),
    )
    proc.start()

    try:
        status, payload = out_queue.get(timeout=timeout_sec)
        proc.join(timeout=2.0)
        if status == "error":
            raise RuntimeError(f"Subprocess failed for {algo_name}: {payload}")
        payload["timeout"] = False
        return payload
    except queue_mod.Empty:
        if proc.is_alive():
            proc.terminate()
            proc.join(timeout=2.0)
        return {
            "algorithm": algo_name,
            "order": None,
            "total_overlap": None,
            "nodes_explored": 0,
            "steps": [],
            "edges_used": [],
            "time_sec": float(timeout_sec),
            "peak_memory_kb": None,
            "accuracy": None,
            "exact_match": False,
            "skipped": False,
            "timeout": True,
            "skip_reason": f"Timed out after {timeout_sec}s",
            "is_demo": is_demo,
        }
    finally:
        if proc.is_alive():
            proc.terminate()
            proc.join(timeout=1.0)
        out_queue.close()


def benchmark_instance(
    data: bytes,
    num_fragments: int,
    overlap_size: int,
    seed: int = 42,
    experiment: str = "fragment_count",
    timeout_sec: float | None = 30.0,
    always_isolate: bool = False,
    algorithms: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Fragment `data`, build W, run all non-demo algorithms, and return CSV rows."""
    fragments, true_order = fragment_file(
        data,
        num_fragments=num_fragments,
        overlap_size=overlap_size,
        seed=seed,
    )
    W = build_overlap_matrix(fragments)
    file_size_bytes = len(data)

    if algorithms is None:
        algorithms = [entry for entry in registry.get_algorithms() if not entry["is_demo"]]

    raw_results: list[dict[str, Any]] = []
    for entry in algorithms:
        if entry.get("is_demo"):
            continue
        algo_name = entry["name"]
        use_subprocess = bool(
            always_isolate or (timeout_sec is not None and algo_name in EXACT_ALGORITHMS)
        )
        res = _run_with_optional_timeout(
            entry=entry,
            fragments=fragments,
            W=W,
            true_order=true_order,
            timeout_sec=timeout_sec,
            use_subprocess=use_subprocess,
        )
        res.setdefault("timeout", False)
        raw_results.append(res)

    optimal_overlap: int | None = None
    for res in raw_results:
        if (
            res["algorithm"] in EXACT_ALGORITHMS
            and not res["skipped"]
            and not res.get("timeout", False)
            and res["total_overlap"] is not None
        ):
            ov = int(res["total_overlap"])
            optimal_overlap = ov if optimal_overlap is None else max(optimal_overlap, ov)

    rows: list[dict[str, Any]] = []
    for res in raw_results:
        timed_out = bool(res.get("timeout", False))
        skipped = bool(res["skipped"])
        tot_ov = res["total_overlap"]

        gap: float | None = None
        if optimal_overlap is not None and not skipped and not timed_out and tot_ov is not None:
            if optimal_overlap == 0:
                gap = 0.0
            else:
                gap = round((optimal_overlap - int(tot_ov)) / optimal_overlap, 6)

        rows.append(
            {
                "experiment": experiment,
                "algorithm": res["algorithm"],
                "seed": int(seed),
                "num_fragments": int(num_fragments),
                "file_size_bytes": int(file_size_bytes),
                "overlap_size": int(overlap_size),
                "time_sec": None if skipped else round(float(res["time_sec"]), 6),
                "peak_memory_kb": res["peak_memory_kb"] if not (skipped or timed_out) else None,
                "total_overlap": tot_ov if not (skipped or timed_out) else None,
                "optimal_overlap": optimal_overlap,
                "gap_to_optimal": gap,
                "nodes_explored": int(res["nodes_explored"]),
                "accuracy": res["accuracy"] if not (skipped or timed_out) else None,
                "exact_match": bool(res["exact_match"]) if not (skipped or timed_out) else False,
                "skipped": skipped,
                "timeout": timed_out,
                "skip_reason": res["skip_reason"],
                "is_demo": bool(res["is_demo"]),
            }
        )

    return rows


def run_benchmark_suite(
    output_csv: str | Path = ROOT_DIR / "results" / "results.csv",
    data: bytes | None = None,
    seeds: Sequence[int] = (1, 2, 3),
    fragment_counts: Sequence[int] = (5, 7, 9, 12),
    default_overlap_size: int = 16,
    file_sizes: Sequence[int] = (),
    file_size_fragment_counts: Sequence[int] = (12, 50),
    overlap_sizes: Sequence[int] = (),
    overlap_fragment_count: int = 10,
    timeout_sec: float | None = 30.0,
) -> pd.DataFrame:
    """Run benchmark sweeps over multiple settings and seeds, saving to `output_csv`."""
    base_data = data if data is not None else _default_source_bytes(min_bytes=20_480)
    rows: list[dict[str, Any]] = []

    for n in fragment_counts:
        algorithms = None
        if n > 9:
            algorithms = [entry for entry in registry.get_algorithms() if entry["name"] != "Brute Force"]
        for seed in seeds:
            rows.extend(
                benchmark_instance(
                    data=base_data,
                    num_fragments=int(n),
                    overlap_size=default_overlap_size,
                    seed=int(seed),
                    experiment="fragment_count",
                    timeout_sec=timeout_sec,
                    algorithms=algorithms,
                )
            )

    if file_sizes:
        all_algos = [a for a in registry.get_algorithms() if not a["is_demo"]]
        exact_only = [a for a in all_algos if a["name"] in EXACT_ALGORITHMS]
        heur_only = [a for a in all_algos if a["name"] not in EXACT_ALGORITHMS]

        for size_bytes in file_sizes:
            payload = make_varied_payload(int(size_bytes), seed=2026)
            for seed in seeds:
                if len(file_size_fragment_counts) == 2 and file_size_fragment_counts[0] != file_size_fragment_counts[1]:
                    n_exact, n_heur = int(file_size_fragment_counts[0]), int(file_size_fragment_counts[1])
                    rows.extend(
                        benchmark_instance(
                            data=payload,
                            num_fragments=n_exact,
                            overlap_size=default_overlap_size,
                            seed=int(seed),
                            experiment="file_size",
                            timeout_sec=timeout_sec,
                            algorithms=exact_only,
                        )
                    )
                    rows.extend(
                        benchmark_instance(
                            data=payload,
                            num_fragments=n_heur,
                            overlap_size=default_overlap_size,
                            seed=int(seed),
                            experiment="file_size",
                            timeout_sec=timeout_sec,
                            algorithms=heur_only,
                        )
                    )
                else:
                    for n in file_size_fragment_counts:
                        rows.extend(
                            benchmark_instance(
                                data=payload,
                                num_fragments=int(n),
                                overlap_size=default_overlap_size,
                                seed=int(seed),
                                experiment="file_size",
                                timeout_sec=timeout_sec,
                            )
                        )

    for ov in overlap_sizes:
        for seed in seeds:
            rows.extend(
                benchmark_instance(
                    data=base_data,
                    num_fragments=overlap_fragment_count,
                    overlap_size=int(ov),
                    seed=int(seed),
                    experiment="overlap_size",
                    timeout_sec=timeout_sec,
                )
            )

    df = pd.DataFrame(rows, columns=contract.RESULT_COLUMNS)
    out_path = Path(output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT_DIR / "results" / "results.csv")
    parser.add_argument("--timeout", type=float, default=15.0, help="Seconds per isolated exact solver")
    args = parser.parse_args()
    df = run_benchmark_suite(
        output_csv=args.output,
        fragment_counts=(5, 7, 9, 12, 15, 18, 25, 50, 100),
        file_sizes=(10 * 1024, 100 * 1024, 1024 * 1024),
        overlap_sizes=(4, 8, 16, 32),
        overlap_fragment_count=8,
        timeout_sec=args.timeout,
    )
    print(f"Saved {len(df)} benchmark rows to {args.output}")
