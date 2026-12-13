"""Framework-free API router, shared by the FastAPI server (app.py) and the browser build (web.py).

    api = Api(load=read_save, store=write_save)
    api.handle("POST", "/api/new", {"seed": 42})   ->  dict  (or raises ApiError)

Persistence is injected: `load(gid) -> dict | None` and `store(gid, save_dict)`. The server
writes JSON files; the browser writes localStorage. Everything else is identical.
"""
from __future__ import annotations

import re
import secrets
import time
from collections import OrderedDict
from typing import Callable

from .game import Game, normalize_seed
from .lore import backstory

GID = re.compile(r"[a-f0-9]{12}")
DIRS = ("up", "down", "left", "right")
ACTIONS = ("point", "say", "guess", "repeat", "idle", "offer", "choose", "move")
READS = ("phrasebook", "journal", "save", "lore")


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status, self.detail = status, detail


def _str(body: dict, key: str, max_len: int | None = None) -> str:
    v = body.get(key)
    if not isinstance(v, str):
        raise ApiError(422, f"'{key}' must be a string")
    if max_len is not None and len(v) > max_len:
        raise ApiError(422, f"'{key}' is longer than {max_len} characters")
    return v


def _int(v) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise ValueError
    return int(v)


def _args(kind: str, body: dict) -> dict:
    """Validate and normalise the body of an action (same rules the server always enforced)."""
    if kind == "point":
        return {"obj": _str(body, "obj")}
    if kind == "say":
        return {"text": _str(body, "text", 200)}
    if kind == "guess":
        return {"form": _str(body, "form").strip().lower(), "meaning": _str(body, "meaning", 40)}
    if kind == "offer":
        items = body.get("items", [])
        if not isinstance(items, list):
            raise ApiError(422, "'items' must be a list")
        try:
            return {"items": [{"key": str(i.get("key", ""))[:40], "count": _int(i.get("count", 0) or 0)}
                              for i in items[:12] if isinstance(i, dict)]}
        except ValueError:
            raise ApiError(422, "'count' must be a number")

    if kind == "choose":
        try:
            index = _int(body.get("index"))
        except ValueError:
            raise ApiError(422, "'index' must be a number")
        if not 0 <= index <= 3:
            raise ApiError(422, "'index' must be between 0 and 3")
        return {"index": index}
    if kind == "move":
        if body.get("dir") not in DIRS:
            raise ApiError(422, f"'dir' must be one of {', '.join(DIRS)}")
        return {"dir": body["dir"]}
    return {}  # repeat, idle


class Api:
    """Live games are cached in memory, least recently used last, bounded by `max_games`.

    Eviction from memory never loses anything: every action is stored first, and an evicted game is
    rebuilt from its save on its next request (saves replay deterministically). Even so, a game used
    within the last `active` seconds is never evicted, so nobody pays a reload mid-play; if every
    cached game is active, the cache is allowed to exceed the cap until some go quiet.
    """

    def __init__(self, load: Callable[[str], dict | None], store: Callable[[str, dict], None],
                 games: dict[str, Game] | None = None, lore: Callable[[Game], dict] = backstory,
                 new_id: Callable[[], str] = lambda: secrets.token_hex(6),
                 max_games: int = 200, active: float = 1800, clock: Callable[[], float] = time.monotonic):
        self.load, self.store, self.lore_for, self.new_id = load, store, lore, new_id
        self.games: dict[str, Game] = OrderedDict() if games is None else games
        self.max_games, self.active, self.clock = max_games, active, clock
        self.seen: dict[str, float] = {}
        self.lore: dict[str, dict] = {}

    # ---------------------------------------------------------------- routing
    def handle(self, method: str, path: str, body: dict | None = None) -> dict:
        method, body = method.upper(), body if isinstance(body, dict) else {}
        parts = path.split("?", 1)[0].strip("/").split("/")
        if parts[:1] != ["api"]:
            raise ApiError(404, "not found")
        route = parts[1:]
        if route in (["new"], ["load"]):
            self._need(method, "POST")
            return self.new(body.get("seed")) if route == ["new"] else self.load_save(body.get("save"))
        if len(route) in (2, 3) and route[0] == "game":
            gid = route[1]
            if len(route) == 2:
                self._need(method, "GET")
                return {"game_id": gid, "state": self.game(gid).state()}
            kind = route[2]
            if kind in READS:
                self._need(method, "GET")
                return self.read(gid, kind)
            if kind in ACTIONS:
                self._need(method, "POST")
                return self.act(gid, kind, body)
        raise ApiError(404, "not found")

    @staticmethod
    def _need(method: str, want: str):
        if method != want:
            raise ApiError(405, "method not allowed")

    # ---------------------------------------------------------------- games
    def game(self, gid: str) -> Game:
        if not GID.fullmatch(gid or ""):
            raise ApiError(404, "no such game")
        if gid not in self.games:
            save = self.load(gid)
            if save is None:
                raise ApiError(404, "no such game")
            self.games[gid] = Game.load(save)
        self._touch(gid)
        return self.games[gid]

    def _touch(self, gid: str) -> None:
        self.seen[gid] = self.clock()
        if isinstance(self.games, OrderedDict):
            self.games.move_to_end(gid)
        self.evict()

    def evict(self) -> list[str]:
        """Drop least-recently-used games beyond `max_games`, skipping any still active."""
        now, gone = self.clock(), []
        for gid in list(self.games):
            if len(self.games) <= self.max_games:
                break
            if now - self.seen.get(gid, now) > self.active:
                del self.games[gid]
                self.seen.pop(gid, None)
                self.lore.pop(gid, None)
                gone.append(gid)
        return gone

    def _start(self, g: Game) -> dict:
        gid = self.new_id()
        self.games[gid] = g
        self.store(gid, g.save())
        self._touch(gid)
        return {"game_id": gid, "lines": [g.public_line(l) for l in g.log], "discoveries": [], "state": g.state()}

    def new(self, seed=None) -> dict:
        if seed is not None and (isinstance(seed, bool) or not isinstance(seed, (str, int))):
            raise ApiError(422, "'seed' must be a string or a number")
        return self._start(Game(normalize_seed(seed)))

    def load_save(self, save) -> dict:
        if not isinstance(save, dict):
            raise ApiError(422, "'save' must be an object")
        try:
            return self._start(Game.load(save))
        except Exception as e:
            raise ApiError(400, f"invalid save: {e}")

    def read(self, gid: str, kind: str) -> dict:
        g = self.game(gid)
        if kind == "phrasebook":
            return g.book.public()
        if kind == "journal":
            return {"journal": g.book.journal}
        if kind == "save":
            return g.save()
        if gid not in self.lore:
            self.lore[gid] = self.lore_for(g)
        return self.lore[gid]

    def act(self, gid: str, kind: str, body: dict) -> dict:
        g, kw = self.game(gid), _args(kind, body)
        out = g.act(kind, **kw)
        self.store(gid, g.save())
        return {"game_id": gid, **out}
