"""FIRST CONTACT — FastAPI server. Run:  uvicorn app:app  then open http://localhost:8000

All game routes live in the framework-free router `contact/api.py`, which the static
GitHub Pages build (web.py, running in Pyodide) shares. This file only adapts it to HTTP
and stores saves as JSON files.
"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from contact.api import Api, ApiError
from contact.game import Game

ROOT = Path(__file__).parent
SAVES = ROOT / "saves"
SAVES.mkdir(exist_ok=True)
GAMES: dict[str, Game] = {}


def _read(gid: str) -> dict | None:
    path = SAVES / f"{gid}.json"  # gid is already validated as 12 hex chars
    return json.loads(path.read_text()) if path.exists() else None


def _write(gid: str, save: dict) -> None:
    (SAVES / f"{gid}.json").write_text(json.dumps(save))


API = Api(load=_read, store=_write, games=GAMES)

app = FastAPI(title="First Contact", version="1.1.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.api_route("/api/{path:path}", methods=["GET", "POST"])
async def api(path: str, request: Request):
    body = None
    if request.method == "POST":
        raw = await request.body()
        try:
            body = json.loads(raw) if raw else {}
        except ValueError:
            raise HTTPException(400, "invalid JSON")
    try:
        return API.handle(request.method, f"/api/{path}", body)
    except ApiError as e:
        raise HTTPException(e.status, e.detail)
