"""FIRST CONTACT — browser router for the static (GitHub Pages) build.

Runs inside Pyodide. The frontend calls `web.handle(method, path, body_json)` instead of
fetch(); it uses the same router as the FastAPI server (contact/api.py), with saves kept
in the browser's localStorage. Bodies and replies cross the JS boundary as JSON strings.
"""
from __future__ import annotations

import json

from contact.api import Api, ApiError

PREFIX = "fc_save_"

try:  # in the browser
    from js import localStorage
except ImportError:  # plain Python (tests): an in-memory stand-in with the same interface
    class _Memory(dict):
        def getItem(self, k):
            return self.get(k)

        def setItem(self, k, v):
            self[k] = str(v)

    localStorage = _Memory()


def _load(gid: str) -> dict | None:
    raw = localStorage.getItem(PREFIX + gid)
    return json.loads(raw) if raw else None


def _store(gid: str, save: dict) -> None:
    localStorage.setItem(PREFIX + gid, json.dumps(save))


API = Api(load=_load, store=_store)


def handle(method: str, path: str, body: str | None = None) -> str:
    """Returns JSON: {"status": 200, "data": ...} or {"status": 4xx, "detail": "..."}."""
    try:
        data = API.handle(method, path, json.loads(body) if body else None)
        return json.dumps({"status": 200, "data": data})
    except ApiError as e:
        return json.dumps({"status": e.status, "detail": e.detail})
    except ValueError as e:
        return json.dumps({"status": 400, "detail": f"bad request: {e}"})
