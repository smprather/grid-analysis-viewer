"""Grab dumper: full/partial snapshots of viewer state triggered from the API.

A "grab" is a point-in-time JSON snapshot of one or more parts of the viewer
state.  A *full* grab captures every part; a *partial* grab captures a named
subset.  Each grab is written to a JSON file, returned to the caller, and
recorded in an in-memory history list so an AI agent can list, re-request, or
clear grabs.  Grabs are pure data: they capture nothing executable and contain
only run/view/selection/evaluation/verdict/hotspot/canvas state.

The dumper is callable, so an AI agent can write ``api.grab(...)`` as well as
``api.grab.list_grabs()`` / ``api.grab.clear_grabs()``.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def to_jsonable(value: Any) -> Any:
    """Convert viewer dataclasses/sets/datetimes to JSON-safe structures."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    if isinstance(value, set):
        return sorted(to_jsonable(v) for v in value)
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if is_dataclass(value) and not isinstance(value, type):
        return to_jsonable(asdict(value))
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat()
    if isinstance(value, Path):
        return str(value)
    return str(value)


class GrabDumper:
    """Dump full or partial grabs of viewer state to JSON files."""

    PARTS = ("view", "selection", "evals", "verdict", "hotspots", "canvas", "run")

    def __init__(self, api) -> None:
        self._api = api
        self._lock = threading.Lock()
        self._history: list[dict] = []

    def __call__(self, kind: str = "full", parts: tuple[str, ...] | None = None,
                 path: str | None = None, grab_dir: str | None = None) -> dict:
        """Produce a grab (invoked as ``api.grab(...)``).

        kind
            "full" captures every PARTS entry; "partial" captures only `parts`.
        parts
            Iterable of part names; required when kind=="partial".
        path
            Explicit output file path.  Defaults to a timestamped name in
            `grab_dir` (or ``./grabs``).
        grab_dir
            Directory used for default output paths.

        Returns ``{grab_id, kind, parts, path, created_at, size_bytes, data}``
        where ``data`` holds the per-part contents.
        """
        if kind == "full":
            parts = tuple(self.PARTS)
        elif kind == "partial":
            if not parts:
                raise ValueError("parts required for partial grab")
            parts = tuple(parts)
            bad = [p for p in parts if p not in self.PARTS]
            if bad:
                raise ValueError(f"unknown grab parts: {bad}")
        else:
            raise ValueError(f"unknown grab kind: {kind!r} (use 'full' or 'partial')")

        parts_data: dict[str, Any] = {}
        for part in parts:
            getter = getattr(self._api, f"_get_{part}", None)
            if getter is None:
                raise ValueError(f"no grab part getter for {part!r}")
            parts_data[part] = to_jsonable(getter())

        grab_id = str(uuid.uuid4())
        created_at = datetime.now(UTC).isoformat()
        if path is None:
            directory = Path(grab_dir or os.path.join(os.getcwd(), "grabs"))
            directory.mkdir(parents=True, exist_ok=True)
            path = str(directory / f"grab_{grab_id[:8]}_{kind}.json")

        text = json.dumps(parts_data, indent=2, sort_keys=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

        record = {
            "grab_id": grab_id,
            "kind": kind,
            "parts": list(parts),
            "path": os.path.abspath(path),
            "created_at": created_at,
            "size_bytes": len(text.encode("utf-8")),
        }
        with self._lock:
            self._history.append(record)

        return {"grab_id": grab_id, "kind": kind, "parts": list(parts),
                "path": record["path"], "created_at": created_at,
                "size_bytes": record["size_bytes"], "data": parts_data}

    def grab(self, kind: str = "full", parts: tuple[str, ...] | None = None,
             path: str | None = None, grab_dir: str | None = None) -> dict:
        """Alias for ``__call__``; explicit method form."""
        return self.__call__(kind=kind, parts=parts, path=path, grab_dir=grab_dir)

    def list_grabs(self) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._history]

    def clear_grabs(self) -> int:
        with self._lock:
            count = len(self._history)
            self._history.clear()
        return count
