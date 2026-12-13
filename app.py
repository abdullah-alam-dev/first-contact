"""FIRST CONTACT — FastAPI server. Run:  uvicorn app:app  then open http://localhost:8000

All game routes live in the framework-free router `contact/api.py`, which the static
GitHub Pages build (web.py, running in Pyodide) shares. This file only adapts it to HTTP
and stores saves as JSON files.
"""
from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from contact.api import Api, ApiError
from contact.game import Game
from contact.storage import SaveStore

ROOT = Path(__file__).parent
SAVES = ROOT / "saves"
# Bounded storage (see contact/storage.py and Api): at most 200 games in memory (LRU), saves on disk
# deleted after 7 days untouched or beyond 5,000 (oldest first). A game touched in the last 30 minutes
# is never evicted from either.
GAMES: OrderedDict[str, Game] = OrderedDict()
STORE = SaveStore(lambda: SAVES, max_saves=5000)
API = Api(load=STORE.load, store=STORE.store, games=GAMES, max_games=200)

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
