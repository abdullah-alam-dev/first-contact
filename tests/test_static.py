"""The static (GitHub Pages) build: the shared router, the browser router web.py, and the site build."""
import json

import pytest

import web
from contact.api import Api, ApiError
from tools.build_static import build


def call(method, path, body=None):
    res = json.loads(web.handle(method, path, None if body is None else json.dumps(body)))
    return res["status"], res.get("data", res.get("detail"))


def test_web_router_plays_a_full_game_and_matches_the_engine():
    from tools.autoplay import Learner
    status, d = call("POST", "/api/new", {"seed": 7})
    assert status == 200
    gid, learner = d["game_id"], Learner(7)
    real = learner.do

    def do(kind, **kw):
        out = real(kind, **kw)
        status, remote = call("POST", f"/api/game/{gid}/{kind}", kw)
        assert status == 200, remote
        assert json.loads(json.dumps(out["state"]))["log"] == remote["state"]["log"]
        return out

    learner.do = do
    learner.play()
    status, st = call("GET", f"/api/game/{gid}")
    assert st["state"]["ending"]["title"] == learner.g.ending["title"]


def test_web_saves_to_local_storage_and_reloads_after_refresh():
    _, d = call("POST", "/api/new", {"seed": 5})
    gid = d["game_id"]
    call("POST", f"/api/game/{gid}/point", {"obj": "star"})
    assert len(json.loads(web.localStorage.getItem(web.PREFIX + gid))["actions"]) == 1
    web.API.games.clear()  # a page refresh: only localStorage survives
    status, st = call("GET", f"/api/game/{gid}")
    assert status == 200 and st["state"]["turn"] == 1


def test_web_errors_come_back_as_status_codes():
    _, d = call("POST", "/api/new", {"seed": 1})
    gid = d["game_id"]
    assert call("POST", f"/api/game/{gid}/move", {"dir": "sideways"})[0] == 422
    assert call("POST", f"/api/game/{gid}/choose", {"index": 9})[0] == 422
    assert call("POST", f"/api/game/{gid}/say", {"text": "x" * 201})[0] == 422
    assert call("GET", "/api/game/000000000000")[0] == 404
    assert call("GET", f"/api/game/{gid}/point")[0] == 405
    assert call("GET", "/api/nope")[0] == 404
    assert call("POST", "/api/load", {"save": {"seed": 1, "actions": [["fly", {}]]}})[0] == 400


def test_shared_router_uses_injected_storage():
    disk = {}
    api = Api(load=disk.get, store=disk.__setitem__, new_id=lambda: "abcdef123456")
    d = api.handle("POST", "/api/new", {"seed": 9})
    assert d["game_id"] == "abcdef123456" and disk["abcdef123456"]["seed"] == 9
    api.handle("POST", "/api/game/abcdef123456/idle", {})
    fresh = Api(load=disk.get, store=disk.__setitem__)  # another process, same storage
    assert fresh.handle("GET", "/api/game/abcdef123456")["state"]["turn"] == 1
    with pytest.raises(ApiError) as e:
        fresh.handle("GET", "/api/game/../../etc")
    assert e.value.status == 404


def test_build_switches_on_static_mode_and_ships_the_engine(tmp_path):
    files = build(tmp_path)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "const STATIC = true" in html and "/*FC_" not in html
    assert "web.py" in files and "contact/api.py" in files and "contact/language.py" in files
    assert all((tmp_path / f).is_file() for f in files) and (tmp_path / ".nojekyll").exists()
    assert json.dumps(files) in html
