"""The alien: a seeded personality with an emotional state that reacts to you.

The alien never speaks English. It speaks only through the Language engine, and
its English presence is limited to narration of what you *see* it do (gestures,
skin colour, posture) — the same context a child gets from a parent.
"""
from __future__ import annotations

import random

from .language import LEXICON, Language, Meaning, english

PERSONALITIES = {
    "luminous": dict(
        title="the Luminous Wanderer", trust=34, fear=25, curiosity=85, patience=80, warmth=1.25, nerves=0.8,
        voice=1.15, blurb="Endlessly curious and quick to delight. Its skin glitters when it is happy.",
        tic=["Its skin glitters faintly.", "Motes of light drift off its fronds.", "It hums a bright little chord."]),
    "wary": dict(
        title="the Watcher at the Edge", trust=22, fear=45, curiosity=60, patience=65, warmth=0.95, nerves=1.3,
        voice=0.9, blurb="Cautious, slow to trust, fiercely loyal once it does. It keeps one eye on the dark.",
        tic=["It glances toward the treeline.", "Its fronds twitch at every sound.", "It keeps the ship at its back."]),
    "solemn": dict(
        title="the Keeper of Names", trust=30, fear=30, curiosity=70, patience=95, warmth=1.05, nerves=1.0,
        voice=0.8, blurb="A grave, patient teacher who treats every word as sacred.",
        tic=["It speaks each sound with great care.", "It inclines its long head, formal.", "Its eyes are very old."]),
    "playful": dict(
        title="the Small Storm", trust=40, fear=20, curiosity=95, patience=55, warmth=1.15, nerves=0.9,
        voice=1.3, blurb="Young, impatient, mischievous — it laughs with its whole body.",
        tic=["It bounces on its heels.", "It spins once, for no reason.", "It snorts a laugh through its gills."]),
}

NARRATION = {
    "greet": ["{name} raises an open hand and waves it, slowly, like a lantern in fog.",
              "{name} lifts a long hand and waves — a gesture it must have learned watching you."],
    "delight": ["{name}'s fronds flare open. Its whole body ripples gold.", "{name} claps its four hands together, ringing.",
                "{name} makes a sound like a bell being struck underwater. Joy."],
    "praise": ["{name} nods its whole body.", "{name} hums, low and approving.", "{name} touches its chest, then points at you. Yes."],
    "correct": ["{name} repeats your words back, rearranged — gently correcting you.",
                "{name} tilts its head, then says it the right way, slowly, for you.",
                "{name} smooths the air with one hand, as if straightening your sentence."],
    "confused": ["{name} tilts its head. Your words mean nothing to it yet.", "{name} blinks, slowly, sideways.",
                 "{name}'s fronds curl into question marks."],
    "english": ["{name} stares. To it, your language is only noise.", "{name} flinches at the unfamiliar sounds.",
                "{name} watches your mouth move, baffled. It does not speak human."],
    "frustrated": ["{name} exhales sharply through its gills.", "{name}'s skin goes grey and blotchy with frustration.",
                   "{name} presses its hands to its head and makes a low, grinding hum."],
    "afraid": ["{name} cowers, its skin blanching white.", "{name}'s fronds snap flat against its skull.",
               "{name} scrambles back, eyes huge."],
    "repeat": ["{name} says it again, slower, shaping every sound.", "{name} leans close and repeats, one syllable at a time."],
    "wrong": ["{name} shakes its head — no.", "{name} makes a soft, disappointed click."],
}


class Alien:
    def __init__(self, lang: Language, seed: int | str):
        rng = random.Random(f"alien:{seed}")
        self.lang = lang
        self.kind = rng.choice(sorted(PERSONALITIES))
        p = PERSONALITIES[self.kind]
        self.p = p
        self.name = lang.proper_name(rng, rng.choice([2, 2, 3])).capitalize()
        self.title = p["title"]
        self.hue = rng.randint(150, 290)  # resting skin hue; trust warms it toward gold
        self.trust = float(p["trust"])
        self.fear = float(p["fear"])
        self.curiosity = float(p["curiosity"])
        self.patience = float(p["patience"])
        self.joy = 20.0
        self.proven: set[str] = set()      # words the player has *used* correctly with it
        self.rng = rng

    # ------------------------------------------------------------------ emotion
    def feel(self, trust=0.0, fear=0.0, curiosity=0.0, patience=0.0, joy=0.0):
        if trust < 0 and self.patience < 30:  # an exhausted teacher takes mistakes harder
            trust *= 1.5
        self.trust += trust * (self.p["warmth"] if trust > 0 else 1)
        self.fear += fear * (self.p["nerves"] if fear > 0 else 1)
        self.curiosity += curiosity
        self.patience += patience
        self.joy += joy
        for k in ("trust", "fear", "curiosity", "patience", "joy"):
            setattr(self, k, max(0.0, min(100.0, getattr(self, k))))

    def tick(self):
        """Time passes: joy fades, patience slowly regrows, fear settles toward its nature."""
        self.joy *= 0.8
        self.feel(patience=1.5)
        self.fear += (self.p["fear"] * 0.6 - self.fear) * 0.08

    @property
    def mood(self) -> str:
        if self.fear >= 60:
            return "afraid"
        if self.joy >= 55:
            return "delighted"
        if self.patience <= 25:
            return "frustrated"
        if self.trust >= 65:
            return "warm"
        if self.curiosity >= 75:
            return "curious"
        return "wary" if self.trust < 30 else "calm"

    def emotions(self) -> dict:
        return {"trust": round(self.trust), "fear": round(self.fear), "curiosity": round(self.curiosity),
                "patience": round(self.patience), "joy": round(self.joy), "mood": self.mood}

    def understood(self, score: float, words: list[str]):
        """React to a player utterance the alien could make sense of."""
        self.proven.update(w for w in words if LEXICON[w].cat not in ("part",) or score >= 1)
        if score >= 1:
            self.feel(trust=1.2, patience=4, joy=30, curiosity=1)
        else:
            self.feel(trust=0.4, patience=1, joy=10)

    def baffled(self, english_noise: bool):
        self.feel(patience=-7 if english_noise else -5, trust=-2 if english_noise else -1, joy=-10, curiosity=1)

    # ------------------------------------------------------------------ speech
    def narrate(self, event: str, rng: random.Random, extra: str = "") -> str:
        text = rng.choice(NARRATION[event]).format(name=self.name)
        if rng.random() < 0.22:
            text += " " + rng.choice(self.p["tic"])
        return (text + (" " + extra if extra else "")).strip()

    def say(self, m: Meaning, *, gesture: str = "talk", narration: str = "", slow: bool = False,
            teach: list | None = None, point_at: str | None = None, skin: str | None = None) -> dict:
        """One alien utterance, in its language, with what you can observe while it speaks."""
        tokens = self.lang.realize(m)
        return {
            "speaker": "alien", "text": " ".join(t.form for t in tokens), "slow_text": self.lang.slow(m),
            "slow": slow, "tokens": [t.to_dict() for t in tokens], "english": english(m), "gesture": gesture,
            "narration": narration, "teach": teach or [], "point_at": point_at, "skin": skin,
            "mood": self.mood, "emotions": self.emotions(), "meaning": m,
        }

    def mime(self, word: str) -> str:
        return f"{self.name} {LEXICON[word].mime}."

    def to_public(self) -> dict:
        return {"name": self.name, "title": self.title, "kind": self.kind, "blurb": self.p["blurb"],
                "hue": self.hue, "voice": self.p["voice"], "emotions": self.emotions(),
                "proven": sorted(self.proven)}
