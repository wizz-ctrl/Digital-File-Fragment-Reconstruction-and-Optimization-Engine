"""Dynamic registry for algorithms and core engine with demo stand-in fallbacks.

If a module file does not exist yet, the registry falls back to the stand-in in
`contract.py` and marks `is_demo=True`. If a module file *does* exist but raises
an error on import, the real error propagates so bugs never hide.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract

ALGO_SPECS: tuple[tuple[str, str, str], ...] = (
    ("Brute Force", "algos/brute_force.py", "algos.brute_force"),
    ("Greedy", "algos/greedy.py", "algos.greedy"),
    ("Dynamic Programming", "algos/dp.py", "algos.dp"),
    ("Graph-Based", "algos/graph_based.py", "algos.graph_based"),
    ("Branch and Bound", "algos/branch_bound.py", "algos.branch_bound"),
)


def _load_module_if_present(rel_path: str, module_name: str):
    """Import `module_name` if `rel_path` exists on disk; return None otherwise."""
    target = ROOT_DIR / rel_path
    if not target.is_file():
        return None
    if module_name in sys.modules:
        return importlib.reload(sys.modules[module_name])
    return importlib.import_module(module_name)


def get_algorithm(name: str) -> dict[str, Any]:
    """Return metadata and `solve` callable for one algorithm by display name."""
    for algo_name, rel_path, module_name in ALGO_SPECS:
        if algo_name == name:
            mod = _load_module_if_present(rel_path, module_name)
            if mod is None:
                return {
                    "name": algo_name,
                    "label": f"{algo_name} (demo)",
                    "solve": contract.fake_solve,
                    "is_demo": True,
                    "module": module_name,
                }
            if not hasattr(mod, "solve"):
                raise AttributeError(f"{rel_path} must define a solve(fragments, W) function")
            return {
                "name": algo_name,
                "label": algo_name,
                "solve": mod.solve,
                "is_demo": False,
                "module": module_name,
            }
    raise KeyError(f"Unknown algorithm: {name}")


def get_algorithms() -> list[dict[str, Any]]:
    """Return all five algorithms in canonical order, using stand-ins where missing."""
    return [get_algorithm(algo_name) for algo_name, _, _ in ALGO_SPECS]


def get_core() -> dict[str, Any]:
    """Return real core functions if available, else indicate demo fallback."""
    frag_mod = _load_module_if_present("core/fragmenter.py", "core.fragmenter")
    ov_mod = _load_module_if_present("core/overlap.py", "core.overlap")

    fragment_fn = getattr(frag_mod, "fragment_file", None) if frag_mod is not None else None
    overlap_fn = getattr(ov_mod, "build_overlap_matrix", None) if ov_mod is not None else None

    if frag_mod is not None and fragment_fn is None:
        raise AttributeError("core/fragmenter.py must define fragment_file(...)")
    if ov_mod is not None and overlap_fn is None:
        raise AttributeError("core/overlap.py must define build_overlap_matrix(...)")

    return {
        "fragment_file": fragment_fn,
        "build_overlap_matrix": overlap_fn,
        "has_fragmenter": fragment_fn is not None,
        "has_overlap": overlap_fn is not None,
        "is_demo": fragment_fn is None or overlap_fn is None,
    }


def load_instance(
    file_bytes: bytes | None = None,
    num_fragments: int = 8,
    overlap_size: int = 16,
    seed: int = 42,
    noise: float = 0.0,
) -> dict[str, Any]:
    """Load fragments and overlap matrix W from real core or fall back to fake data."""
    core = get_core()
    if file_bytes is not None and not core["is_demo"]:
        fragments, true_order = core["fragment_file"](
            file_bytes,
            num_fragments=num_fragments,
            overlap_size=overlap_size,
            seed=seed,
        )
        W = core["build_overlap_matrix"](fragments)
        return {
            "fragments": fragments,
            "W": W,
            "true_order": true_order,
            "is_demo": False,
            "demo_reason": "",
        }

    fragments, W, true_order = contract.make_fake_instance(
        n=num_fragments,
        overlap=overlap_size,
        seed=seed,
        noise=noise,
    )
    reason = "No input file provided" if file_bytes is None else "Core engine incomplete"
    return {
        "fragments": fragments,
        "W": W,
        "true_order": true_order,
        "is_demo": True,
        "demo_reason": reason,
    }
