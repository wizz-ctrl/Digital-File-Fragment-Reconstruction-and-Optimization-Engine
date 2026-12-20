"""Backend API & static React+Three.js server for File Forge.

Run from the repository root:
    python -m web.server
"""

from __future__ import annotations

import base64
import json
import mimetypes
import sys
from threading import Lock
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import contract
import registry
from core.overlap import longest_overlap
from core.benchmark import _run_with_optional_timeout

DIST_DIR = ROOT_DIR / "frontend" / "dist"
FALLBACK_HTML = ROOT_DIR / "web" / "index.html"
RUN_LOCK = Lock()
ISOLATE_AT = {"Brute Force": 10, "Dynamic Programming": 15, "Branch and Bound": 12}


def _discover_samples() -> list[dict[str, Any]]:
    data_dir = ROOT_DIR / "data"
    if not data_dir.is_dir():
        return []
    return [
        {"name": p.name, "size_bytes": p.stat().st_size}
        for p in sorted(data_dir.iterdir())
        if p.is_file()
    ]


def _load_benchmarks() -> dict[str, Any]:
    csv_path = ROOT_DIR / "results" / "sprint3.csv"
    if not csv_path.is_file():
        csv_path = ROOT_DIR / "results" / "results.csv"
    if csv_path.is_file():
        df = pd.read_csv(csv_path)
        is_demo = False
        source = f"results/{csv_path.name}"
    else:
        df = contract.generate_fake_results()
        is_demo = True
        source = "contract.generate_fake_results() (demo)"

    records = df.astype(object).where(pd.notna(df), None).to_dict(orient="records")
    return {"source": source, "is_demo": is_demo, "rows": records}


def _handle_run(payload: dict[str, Any]) -> dict[str, Any]:
    source_mode = str(payload.get("source_mode", "sample"))
    num_fragments = max(4, min(100, int(payload.get("num_fragments", 8))))
    overlap_size = max(4, min(64, int(payload.get("overlap_size", 16))))
    seed = int(payload.get("seed", 42))
    noise = float(payload.get("noise", 0.0))
    selected = set(payload.get("selected_algos") or list(contract.ALGORITHM_NAMES))

    file_bytes: bytes | None = None
    source_label = "Synthetic Instance"

    if source_mode == "sample":
        sample_name = str(payload.get("sample_name", ""))
        sample_path = (ROOT_DIR / "data" / sample_name).resolve()
        data_root = (ROOT_DIR / "data").resolve()
        if sample_name and sample_path.parent == data_root and sample_path.is_file():
            file_bytes = sample_path.read_bytes()
            source_label = sample_name
        else:
            raise ValueError(f"Sample file not found: {sample_name}")
    elif source_mode == "upload":
        b64_data = payload.get("file_b64")
        if not b64_data:
            raise ValueError("No uploaded file bytes received.")
        file_bytes = base64.b64decode(b64_data, validate=True)
        source_label = str(payload.get("file_name") or "Uploaded file")
    elif source_mode != "synthetic":
        raise ValueError("Choose a sample, upload, or synthetic instance.")

    instance = registry.load_instance(
        file_bytes=file_bytes,
        num_fragments=num_fragments,
        overlap_size=overlap_size,
        seed=seed,
        noise=noise,
    )

    fragments = instance["fragments"]
    W = instance["W"]
    true_order = instance.get("true_order")

    results: list[dict[str, Any]] = []
    for entry in registry.get_algorithms():
        if entry["name"] not in selected:
            continue
        if not entry["is_demo"] and len(fragments) >= ISOLATE_AT.get(entry["name"], float("inf")):
            res = _run_with_optional_timeout(entry, fragments, W, true_order, 15.0, True)
        else:
            res = contract.run_algo(
                entry["solve"], fragments, W, true_order=true_order,
                algo_name=entry["label"], is_demo=entry["is_demo"],
            )
        download_b64 = None
        if not res["skipped"] and res["order"] is not None:
            if source_mode == "synthetic" and noise > 0:
                order = res["order"]
                parts = [fragments[order[0]]]
                for left, right in contract.edges_used(order):
                    overlap = longest_overlap(fragments[left], fragments[right])
                    parts.append(fragments[right][overlap:])
                merged = b"".join(parts)
            else:
                merged = contract.merge_fragments(fragments, res["order"], W=W)
            download_b64 = base64.b64encode(merged).decode("ascii")

        results.append(
            {
                "algorithm": res["algorithm"],
                "base_name": entry["name"],
                "time_sec": round(float(res["time_sec"]), 6),
                "peak_memory_kb": res["peak_memory_kb"],
                "total_overlap": res["total_overlap"],
                "nodes_explored": res["nodes_explored"],
                "accuracy": round(float(res["accuracy"]), 5)
                if res["accuracy"] is not None
                else None,
                "exact_match": res["exact_match"],
                "is_demo": res["is_demo"],
                "skipped": res["skipped"] or res.get("timeout", False),
                "timeout": res.get("timeout", False),
                "skip_reason": res["skip_reason"],
                "order": res["order"],
                "steps": res["steps"],
                "edges_used": res["edges_used"],
                "download_b64": download_b64,
            }
        )

    return {
        "source_label": source_label,
        "is_demo_instance": bool(instance.get("is_demo", False)),
        "demo_reason": instance.get("demo_reason", ""),
        "num_fragments": len(fragments),
        "total_bytes": sum(len(f) for f in fragments),
        "true_order": true_order,
        "W": W,
        "results": results,
    }


class FileForgeHandler(BaseHTTPRequestHandler):
    """Serves the compiled React+Three.js frontend and JSON API endpoints."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_bytes(self, content: bytes, content_type: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, data: Any, status: HTTPStatus = HTTPStatus.OK) -> None:
        self._send_bytes(
            json.dumps(data, allow_nan=False).encode("utf-8"),
            "application/json; charset=utf-8",
            status=status,
        )

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/api/init":
            algos = [
                {"name": a["name"], "label": a["label"], "is_demo": a["is_demo"]}
                for a in registry.get_algorithms()
            ]
            self._send_json(
                {
                    "samples": _discover_samples(),
                    "algorithms": algos,
                    "benchmarks": _load_benchmarks(),
                }
            )
            return

        if path == "/api/benchmarks":
            self._send_json(_load_benchmarks())
            return

        # Serve compiled Vite React+Three.js dist assets
        if DIST_DIR.is_dir():
            rel = path.lstrip("/") or "index.html"
            candidate = (DIST_DIR / rel).resolve()
            if candidate.is_file() and (candidate == DIST_DIR.resolve() or DIST_DIR.resolve() in candidate.parents):
                mime, _ = mimetypes.guess_type(str(candidate))
                self._send_bytes(candidate.read_bytes(), mime or "application/octet-stream")
                return
            index_file = DIST_DIR / "index.html"
            if index_file.is_file():
                self._send_bytes(index_file.read_bytes(), "text/html; charset=utf-8")
                return

        if FALLBACK_HTML.is_file():
            self._send_bytes(FALLBACK_HTML.read_bytes(), "text/html; charset=utf-8")
            return

        self._send_json({"error": "Frontend build not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path != "/api/run":
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            payload = json.loads(raw.decode("utf-8")) if raw else {}
            # Solver measurements use process-wide tracemalloc.
            with RUN_LOCK:
                result = _handle_run(payload)
            self._send_json(result)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the threaded File Forge HTTP server."""
    server = ThreadingHTTPServer((host, port), FileForgeHandler)
    print(f"File Forge running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
