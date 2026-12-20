"""WSGI entrypoint for the File Forge API on Vercel."""

import json
from http import HTTPStatus

from web.server import RUN_LOCK, _handle_run, _load_benchmarks, initial_data


def app(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "")

    def respond(status, payload):
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        start_response(f"{status.value} {status.phrase}", [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(body))),
        ])
        return [body]

    if path == "/api/init" and method == "GET":
        return respond(HTTPStatus.OK, initial_data())
    if path == "/api/benchmarks" and method == "GET":
        return respond(HTTPStatus.OK, _load_benchmarks())
    if path == "/api/run" and method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
            if length <= 0:
                raise ValueError("Send a JSON request body.")
            payload = json.loads(environ["wsgi.input"].read(length))
            if not isinstance(payload, dict):
                raise ValueError("Send a JSON object.")
            with RUN_LOCK:
                result = _handle_run(payload)
        except (ValueError, TypeError, KeyError) as error:
            return respond(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        return respond(HTTPStatus.OK, result)
    return respond(HTTPStatus.NOT_FOUND, {"error": "Not found"})
