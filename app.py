"""FIRST CONTACT — FastAPI server. Run:  uvicorn app:app  then open http://localhost:8000"""
from __future__ import annotations

import json
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from contact.game import Game, normalize_seed
from contact.lore import backstory

ROOT = Path(__file__).parent
SAVES = ROOT / "saves"
SAVES.mkdir(exist_ok=True)
GAMES: dict[str, Game] = {}
LORE: dict[str, dict] = {}

app = FastAPI(title="First Contact", version="1.0.0")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class NewGame(BaseModel):
    seed: str | int | None = None


class Say(BaseModel):
    text: str = Field(max_length=200)


class Point(BaseModel):
    obj: str


class Guess(BaseModel):
    form: str
    meaning: str = Field(max_length=40)


class Offer(BaseModel):
    items: list[dict] = []


class Choose(BaseModel):
    index: int = Field(ge=0, le=3)


class Move(BaseModel):
    dir: str = Field(pattern="^(up|down|left|right)$")


class Load(BaseModel):
    save: dict


def game(gid: str) -> Game:
    if not re.fullmatch(r"[a-f0-9]{12}", gid):
        raise HTTPException(404, "no such game")
    if gid not in GAMES:
        path = SAVES / f"{gid}.json"
        if not path.exists():
            raise HTTPException(404, "no such game")
        GAMES[gid] = Game.load(json.loads(path.read_text()))
    return GAMES[gid]


def act(gid: str, kind: str, **kw) -> dict:
    g = game(gid)
    out = g.act(kind, **kw)
    (SAVES / f"{gid}.json").write_text(json.dumps(g.save()))
    return {"game_id": gid, **out}


def _start(g: Game) -> dict:
    gid = secrets.token_hex(6)
    GAMES[gid] = g
    (SAVES / f"{gid}.json").write_text(json.dumps(g.save()))
    opening = [g.public_line(l) for l in g.log]
    return {"game_id": gid, "lines": opening, "discoveries": [], "state": g.state()}


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.post("/api/new")
def new_game(body: NewGame):
    return _start(Game(normalize_seed(body.seed)))


@app.post("/api/load")
def load_game(body: Load):
    try:
        return _start(Game.load(body.save))
    except Exception as e:
        raise HTTPException(400, f"invalid save: {e}")


@app.get("/api/game/{gid}")
def get_state(gid: str):
    return {"game_id": gid, "state": game(gid).state()}


@app.get("/api/game/{gid}/phrasebook")
def phrasebook(gid: str):
    return game(gid).book.public()


@app.get("/api/game/{gid}/journal")
def journal(gid: str):
    return {"journal": game(gid).book.journal}


@app.get("/api/game/{gid}/save")
def save(gid: str):
    return game(gid).save()


@app.get("/api/game/{gid}/lore")
def lore(gid: str):
    if gid not in LORE:
        LORE[gid] = backstory(game(gid))
    return LORE[gid]


@app.post("/api/game/{gid}/point")
def point(gid: str, body: Point):
    return act(gid, "point", obj=body.obj)


@app.post("/api/game/{gid}/say")
def say(gid: str, body: Say):
    return act(gid, "say", text=body.text)


@app.post("/api/game/{gid}/guess")
def guess(gid: str, body: Guess):
    return act(gid, "guess", form=body.form.strip().lower(), meaning=body.meaning)


@app.post("/api/game/{gid}/repeat")
def repeat(gid: str):
    return act(gid, "repeat")


@app.post("/api/game/{gid}/idle")
def idle(gid: str):
    return act(gid, "idle")


@app.post("/api/game/{gid}/offer")
def offer(gid: str, body: Offer):
    items = [{"key": str(i.get("key", ""))[:40], "count": int(i.get("count", 0) or 0)} for i in body.items[:12]]
    return act(gid, "offer", items=items)


@app.post("/api/game/{gid}/choose")
def choose(gid: str, body: Choose):
    return act(gid, "choose", index=body.index)


@app.post("/api/game/{gid}/move")
def move(gid: str, body: Move):
    return act(gid, "move", dir=body.dir)
