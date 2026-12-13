"""API smoke tests through FastAPI's TestClient."""
import pytest
from fastapi.testclient import TestClient

import app as server


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "SAVES", tmp_path)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    server.GAMES.clear()
    return TestClient(server.app)


def new(client, seed=42):
    r = client.post("/api/new", json={"seed": seed})
    assert r.status_code == 200
    return r.json()


def test_index_and_static(client):
    r = client.get("/")
    assert r.status_code == 200 and "FIRST CONTACT" in r.text


def test_new_game_state_hides_untaught_meanings(client):
    d = new(client)
    st = d["state"]
    assert st["seed"] == 42 and st["mission"]["index"] == 0 and len(st["scene"]) == 11
    assert d["lines"][0]["speaker"] in ("alien", "system", "narrator")
    alien_line = next(l for l in d["lines"] if l["speaker"] == "alien")
    assert alien_line["english"] is None  # no free translations
    assert all(w["status"] != "confirmed" for w in st["phrasebook"]["words"])


def test_point_say_guess_repeat_idle(client):
    gid = new(client)["game_id"]
    r = client.post(f"/api/game/{gid}/point", json={"obj": "fire"}).json()
    assert any(w["gloss"] == "fire" for w in r["state"]["phrasebook"]["words"])
    assert any(d["kind"] == "learned" for d in r["discoveries"])
    form = next(w["form"] for w in r["state"]["phrasebook"]["words"] if w["gloss"] == "fire")
    r = client.post(f"/api/game/{gid}/say", json={"text": form}).json()
    assert r["state"]["log"][-2]["speaker"] == "you" or r["state"]["log"][-1]["speaker"] == "alien"
    r = client.post(f"/api/game/{gid}/guess", json={"form": form, "meaning": "fire"}).json()
    assert r["state"]["turn"] == 3
    assert client.post(f"/api/game/{gid}/repeat").json()["lines"][0]["slow"] is True
    assert client.post(f"/api/game/{gid}/idle").status_code == 200


def test_validation_and_unknown_game(client):
    gid = new(client)["game_id"]
    assert client.post(f"/api/game/{gid}/move", json={"dir": "sideways"}).status_code == 422
    assert client.post(f"/api/game/{gid}/choose", json={"index": 9}).status_code == 422
    assert client.get("/api/game/000000000000").status_code == 404
    assert client.get("/api/game/../../etc").status_code == 404


def test_phrasebook_journal_lore_endpoints(client):
    gid = new(client, "lore-test")["game_id"]
    assert "words" in client.get(f"/api/game/{gid}/phrasebook").json()
    assert client.get(f"/api/game/{gid}/journal").json()["journal"]
    lore = client.get(f"/api/game/{gid}/lore").json()
    assert lore["source"] == "local" and lore["text"].startswith("DOSSIER")


def test_save_load_and_restart_from_disk(client):
    gid = new(client, 5)["game_id"]
    client.post(f"/api/game/{gid}/point", json={"obj": "star"})
    save = client.get(f"/api/game/{gid}/save").json()
    assert save["seed"] == 5 and len(save["actions"]) == 1
    loaded = client.post("/api/load", json={"save": save}).json()
    assert loaded["state"]["phrasebook"] == client.get(f"/api/game/{gid}").json()["state"]["phrasebook"]
    server.GAMES.clear()  # simulate a server restart: the game is rebuilt from its JSON save
    assert client.get(f"/api/game/{gid}").json()["state"]["turn"] == 1


def test_full_playthrough_over_api_matches_engine(client):
    from tools.autoplay import Learner
    gid = new(client, 2026)["game_id"]
    learner = Learner(2026)
    real = learner.do

    def do(kind, **kw):
        out = real(kind, **kw)
        assert client.post(f"/api/game/{gid}/{kind}", json=kw).status_code == 200
        return out

    learner.do = do
    learner.play()
    st = client.get(f"/api/game/{gid}").json()["state"]
    assert st["ending"]["title"] == learner.g.ending["title"]
    assert all(m["done"] for m in st["missions"])


def test_gemini_lore_is_optional_and_sanitized(client, monkeypatch):
    import io
    import json

    from contact import lore
    from contact.game import Game
    g = Game(3)
    assert lore.gemini(g) is None  # no key -> no network call at all
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    seen = {}

    def fake_urlopen(req, timeout):
        seen["prompt"] = json.loads(req.data)["contents"][0]["parts"][0]["text"]
        body = {"candidates": [{"content": {"parts": [{"text": "**A wanderer** from a dusk world."}]}}]}
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(lore.urllib.request, "urlopen", fake_urlopen)
    out = lore.backstory(g)
    assert out["source"] == "gemini" and out["text"] == "DOSSIER — A wanderer from a dusk world."
    assert "Do NOT invent any alien words" in seen["prompt"] and g.alien.name in seen["prompt"]

    def broken(req, timeout):
        raise OSError("offline")

    monkeypatch.setattr(lore.urllib.request, "urlopen", broken)
    assert lore.backstory(g)["source"] == "local"
