"""Play a full game against a *running server*, over HTTP only.

The learner decides each move from its own local mirror of the game; every move is
sent to the server, and the server's state must stay identical to the mirror.

    uvicorn app:app --port 8000 &
    python -m tools.api_playthrough 42 --url http://localhost:8000
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.autoplay import Learner  # noqa: E402

ENDPOINT = {"point": "point", "say": "say", "guess": "guess", "repeat": "repeat", "idle": "idle",
            "offer": "offer", "choose": "choose", "move": "move"}


def post(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body or {}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def run(seed, base):
    res = post(f"{base}/api/new", {"seed": seed})
    gid = res["game_id"]
    learner = Learner(seed)
    real_do = learner.do
    calls = 0

    def do(kind, **kw):  # mirror every action to the server and compare
        nonlocal calls
        local = real_do(kind, **kw)
        remote = post(f"{base}/api/game/{gid}/{ENDPOINT[kind]}", kw)
        calls += 1
        a, b = json.loads(json.dumps(local["state"])), remote["state"]  # tuples -> lists, as over the wire
        assert a["scores"] == b["scores"] and a["mission"] == b["mission"] and a["log"] == b["log"], \
            f"server diverged at turn {a['turn']}"
        return local

    learner.do = do
    learner.play()
    state = json.load(urllib.request.urlopen(f"{base}/api/game/{gid}"))["state"]
    book = json.load(urllib.request.urlopen(f"{base}/api/game/{gid}/phrasebook"))
    return gid, calls, state, book


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", nargs="*", default=["42"])
    ap.add_argument("--url", default="http://localhost:8000")
    a = ap.parse_args()
    for s in a.seeds:
        seed = int(s) if s.lstrip("-").isdigit() else s
        gid, calls, st, book = run(seed, a.url.rstrip("/"))
        e = st["ending"]
        print(f"seed {seed}: game {gid} — {calls} HTTP actions, server state matched the mirror at every step")
        print(f"  language {st['language']['name']}, alien {st['alien']['name']} ({st['alien']['title']})")
        print(f"  missions {[m['title'] + (' ✓' if m['done'] else ' ✗') for m in st['missions']]}")
        print(f"  phrasebook: {book['confirmed']} confirmed / {book['heard']} heard; "
              f"grammar found: {[g['title'] for g in book['grammar'] if g['found']]}")
        print(f"  ENDING: {e['title']} — fluency {e['fluency']} ({e['grade']}), trust {e['trust']}, answer “{e['answer']}”")


if __name__ == "__main__":
    main()
