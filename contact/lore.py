"""Backstory for the alien: deterministic templates, optionally enriched by Gemini.

Gemini only ever writes English flavour text *about* the alien (a field dossier).
It never speaks for the alien and never sees or produces the invented language,
apart from the proper names we hand it. Without GEMINI_API_KEY everything works.
"""
from __future__ import annotations

import json
import os
import random
import re
import urllib.request

from .game import Game

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"  # tests point this at a local fake

ORIGINS = ["a tidally locked world where it is always dusk", "an ocean moon under a green gas giant",
           "a ring of hollowed asteroids", "a desert planet that sings when the wind rises",
           "a world of glass forests and slow, enormous tides"]
REASONS = ["Its ship was crippled by a storm in the upper atmosphere.",
           "It followed a signal it believed was a greeting.", "It was searching for a lost child-ship.",
           "Its people send one listener to every world that makes music."]
CUSTOMS = ["Among its people, a name is a gift you can only receive.",
           "Its people believe a word means nothing until it is spoken back.",
           "Its people trade in songs; an unanswered greeting is a grave insult.",
           "Its people mark trust by changing skin colour to match a friend's."]


def fallback(g: Game) -> str:
    r = random.Random(f"lore:{g.seed}")
    a = g.alien
    return (f"DOSSIER — {a.name}, {a.title}. Origin: {r.choice(ORIGINS)}. {r.choice(REASONS)} "
            f"{a.p['blurb']} {r.choice(CUSTOMS)} Its language, which its kind call {g.lang.name}, "
            f"has never been heard by a human. There is no translator.")


def gemini(g: Game, timeout: float = 8.0) -> str | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    a = g.alien
    prompt = (
        "Write a short, evocative field dossier (max 90 words, English only, no headings, no lists) about an alien "
        f"named {a.name}, known as '{a.title}'. Personality: {a.p['blurb']} Its language is called {g.lang.name}. "
        "It has just landed on Earth and cannot speak any human language. Do NOT invent any alien words, phrases "
        "or quotes; use no alien vocabulary besides the two names given. Third person, cinematic, understated.")
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(
        f"{ENDPOINT}/{model}:generateContent",
        data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:  # network, quota, schema — the game never depends on this
        return None
    text = re.sub(r"[*#_`\"“”]", "", text).strip()
    return ("DOSSIER — " + text)[:700] if text else None


def backstory(g: Game) -> dict:
    text = gemini(g)
    return {"text": text or fallback(g), "source": "gemini" if text else "local"}
