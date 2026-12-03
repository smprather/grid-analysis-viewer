"""HTTP JSON server exposing :class:`RemoteControl` to AI agents.

Endpoints (all JSON):

    POST /api/<method>   body: {"args": [...], "kwargs": {...}}
    GET  /api/<method>   equivalent with no body
    GET  /api/methods    list of exposed method names
    GET  /api/status     shorthand for get_status

Run:

    python -m grid_analysis_viewer.remote.server --port 8765

All handler logic runs on the Qt main thread via RemoteControl's marshaller,
so worker threads never touch Qt directly.
"""

from __future__ import annotations

import argparse
import http.server
import json
from typing import Any

from grid_analysis_viewer.remote.api import RemoteControl


class RemoteHandler(http.server.BaseHTTPRequestHandler):
    """Request handler: dispatch JSON-RPC style calls to RemoteControl."""

    server_version = "grid-analysis-viewer-remote/0.1"

    # Methods exposed over HTTP.  Names map 1:1 to RemoteControl methods.
    EXPOSED = (
        "get_status",
        "load_run",
        "get_run_info",
        "get_view",
        "set_view",
        "get_selection",
        "set_selection",
        "set_filter",
        "set_select",
        "clear_select",
        "pin",
        "unpin",
        "reevaluate",
        "get_evals",
        "get_verdict",
        "get_hotspots",
        "get_canvas_state",
        "grab",
        "list_grabs",
        "clear_grabs",
    )

    # ------------------------------------------------------------------ #
    # boilerplate
    # ------------------------------------------------------------------ #
    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        # Silence default stderr logging; keep output clean.
        return

    def _send_json(self, status: int, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self) -> dict[str, Any] | None:
        length = int(self.headers.get("Content-Length", 0) or 0)
        if not length:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    # ------------------------------------------------------------------ #
    # routing
    # ------------------------------------------------------------------ #
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        segments = [s for s in path.split("/") if s]
        if segments == ["api"]:
            self._send_json(200, {"methods": sorted(self.EXPOSED)})
            return
        if segments == ["api", "status"]:
            self._call("get_status", {})
            return
        if len(segments) == 2 and segments[0] == "api":
            self._call(segments[1], {})
            return
        self._send_json(404, {"error": "not found", "path": self.path})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        segments = [s for s in path.split("/") if s]
        if len(segments) == 2 and segments[0] == "api":
            body = self._read_body() or {}
            args = body.get("args", [])
            kwargs = body.get("kwargs", {})
            self._call(segments[1], kwargs, args)
            return
        self._send_json(404, {"error": "not found", "path": self.path})

    # ------------------------------------------------------------------ #
    # dispatch
    # ------------------------------------------------------------------ #
    def _call(self, method: str, kwargs: dict[str, Any],
              args: list[Any] | None = None) -> None:
        if method not in self.EXPOSED:
            self._send_json(404, {"error": "method not exposed", "method": method})
            return
        if args is None:
            args = []
        api: RemoteControl = self.server.api  # type: ignore[attr-defined]
        try:
            fn = getattr(api, method)
            result = fn(*args, **kwargs)
            self._send_json(200, {"ok": True, "result": result})
        except TypeError as exc:
            self._send_json(400, {"error": "bad arguments", "detail": str(exc)})
        except ValueError as exc:
            self._send_json(400, {"error": "invalid request", "detail": str(exc)})
        except RuntimeError as exc:
            self._send_json(409, {"error": "conflict", "detail": str(exc)})
        except Exception as exc:  # noqa: BLE001 - surface to AI agent
            self._send_json(500, {"error": type(exc).__name__, "detail": str(exc)})


class RemoteHTTPServer(http.server.ThreadingHTTPServer):
    """ThreadingHTTPServer carrying a RemoteControl instance."""

    api: RemoteControl

    def __init__(self, address, handler, api: RemoteControl) -> None:
        self.api = api
        super().__init__(address, handler)


def serve(api: RemoteControl, host: str = "127.0.0.1", port: int = 8765) -> RemoteHTTPServer:
    """Start serving ``api`` on ``host:port`` (blocking)."""
    server = RemoteHTTPServer((host, port), RemoteHandler, api)
    print(f"remote control listening on http://{host}:{port}")
    server.serve_forever()
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="grid-analysis-viewer-remote",
        description="Run the Grid Analysis Viewer remote-control HTTP server.",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.parse_args(argv)

    print("remote server requires a constructed MainWindow; use via cli --remote")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
