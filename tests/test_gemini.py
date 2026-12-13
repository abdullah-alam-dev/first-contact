"""The optional Gemini layer, end to end over real HTTP against a local fake Gemini server.

No API key is available to this project's tests, so nothing here talks to Google. The fake server
returns a response in the documented generateContent format (tests/fixtures/), and also misbehaves
(slow, rate-limited, broken, safety-blocked) to prove the game always falls back to its templates.
"""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from contact import lore
from contact.game import Game

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "gemini_generate_content.json").read_text(encoding="utf-8"))


class FakeGemini(BaseHTTPRequestHandler):
    mode, seen = "ok", []

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        FakeGemini.seen.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": json.loads(body)})
        mode = FakeGemini.mode
        if mode == "slow":
            time.sleep(2)
        status, payload = {
            "ok": (200, FIXTURE),
            "slow": (200, FIXTURE),
            "rate_limited": (429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}),
            "server_error": (500, {"error": {"code": 500}}),
            "blocked": (200, {"promptFeedback": {"blockReason": "SAFETY"}}),
            "empty": (200, {"candidates": [{"content": {"parts": [{"text": "  **  "}]}}]}),
        }.get(mode, (200, None))
        data = b"{not json" if payload is None else json.dumps(payload).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except OSError:  # the client already gave up (timeout test)
            pass


@pytest.fixture()
def fake(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGemini)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    FakeGemini.mode, FakeGemini.seen = "ok", []
    monkeypatch.setattr(lore, "ENDPOINT", f"http://127.0.0.1:{server.server_port}/v1beta/models")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    yield FakeGemini
    server.shutdown()


def test_request_is_well_formed_and_response_is_parsed(fake):
    g = Game(42)
    out = lore.backstory(g)
    assert out["source"] == "gemini"
    assert out["text"].startswith("DOSSIER — Field dossier. It came down through the storm")
    assert "*" not in out["text"] and len(out["text"]) <= 700
    req = fake.seen[0]
    assert req["path"] == "/v1beta/models/gemini-2.5-flash:generateContent"
    assert req["headers"]["x-goog-api-key"] == "test-key-not-real"  # key in a header, never in the URL
    assert "key=" not in req["path"]
    prompt = req["body"]["contents"][0]["parts"][0]["text"]
    assert g.alien.name in prompt and g.lang.name in prompt and "Do NOT invent any alien words" in prompt


def test_model_can_be_overridden(fake, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-pro")
    lore.backstory(Game(1))
    assert fake.seen[0]["path"] == "/v1beta/models/gemini-2.5-pro:generateContent"


def test_slow_gemini_times_out_and_falls_back(fake):
    fake.mode = "slow"
    g = Game(3)
    t = time.monotonic()
    assert lore.gemini(g, timeout=0.5) is None  # a real socket timeout, not a mock
    assert time.monotonic() - t < 1.8
    fake.mode = "ok"


@pytest.mark.parametrize("mode", ["rate_limited", "server_error", "blocked", "empty", "malformed"])
def test_any_failure_falls_back_to_the_local_dossier(fake, mode):
    fake.mode = mode
    g = Game(5)
    out = lore.backstory(g)
    assert out == {"text": lore.fallback(g), "source": "local"}


def test_no_key_means_no_network_at_all(fake, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    assert lore.backstory(Game(7))["source"] == "local"
    assert fake.seen == []


def test_lore_endpoint_serves_gemini_text_through_the_api(fake):
    from contact.api import Api
    disk = {}
    api = Api(load=disk.get, store=disk.__setitem__)
    gid = api.handle("POST", "/api/new", {"seed": 42})["game_id"]
    assert api.handle("GET", f"/api/game/{gid}/lore")["source"] == "gemini"
    fake.mode = "server_error"  # cached per game: one Gemini call per game, not per page view
    assert api.handle("GET", f"/api/game/{gid}/lore")["source"] == "gemini"
    assert len(fake.seen) == 1
