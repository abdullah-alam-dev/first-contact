"""Game orchestrator: scene, player actions, scoring, endings, and replayable saves.

Every action is recorded; a save is just {seed, actions}. Loading replays them, so
saves can never drift out of sync with the deterministic language and alien.
"""
from __future__ import annotations

import random
import re
from statistics import mean

from .alien import Alien
from .language import LEXICON, NP, Language, Meaning, english
from .missions import MISSIONS
from .phrasebook import Phrasebook

M = Meaning
COLORS = ["red", "blue", "green", "gold"]
# id, noun, quality (None = random colour), count range, fact sentence taught on repeated pointing, x%, y%
SCENE = [
    ("ship", "ship", "broken", (1, 1), M(subj=NP("storm"), verb="break", obj=NP("ship"), tense="past"), 80, 40),
    ("star", "star", "bright", (1, 1), M(subj=NP("we"), verb="leave", obj=NP("home"), tense="past"), 64, 9),
    ("fire", "fire", "hot", (1, 1), M(subj=NP("fire"), verb="hurt", obj=NP("hand")), 57, 80),
    ("water", "water", "cold", (1, 1), M(subj=NP("we"), verb="drink", obj=NP("water")), 15, 84),
    ("stone", "stone", None, (2, 4), M(subj=NP("you"), verb="throw", obj=NP("stone")), 27, 91),
    ("crystal", "crystal", None, (1, 2), M(subj=NP("i"), verb="like", obj=NP("crystal")), 93, 76),
    ("fruit", "fruit", None, (2, 5), M(subj=NP("we"), verb="eat", obj=NP("fruit")), 70, 90),
    ("flower", "flower", None, (1, 3), M(subj=NP("i"), verb="want", obj=NP("flower")), 6, 68),
    ("tree", "tree", "big", (1, 1), M(subj=NP("i"), verb="see", obj=NP("tree")), 21, 62),
    ("rope", "rope", None, (1, 1), M(subj=NP("you"), verb="hold", obj=NP("rope")), 85, 92),
    ("light", "light", "bright", (1, 1), M(subj=NP("light"), verb="help", obj=NP("we")), 64, 58),
]
ENGLISH_HINTS = {"the", "a", "is", "what", "hello", "hi", "yes", "no", "you", "i", "me", "and", "it", "this", "want",
                 "give", "go", "please", "help", "stop", "are", "do", "my", "your", "name", "thanks", "friend"}
ENDINGS = {
    "kin": ("Kinship", "It understood you, and it chose you. Before it leaves, it gives you a name in its own tongue — "
                       "'{gift}' — and presses its forehead to yours."),
    "envoy": ("The Envoy", "You could speak with it, word for word. But something stayed guarded between you. "
                           "It leaves you a message to give your world, and goes."),
    "gesture": ("Friends Without Words", "You never quite caught the language. It didn't matter as much as you feared. "
                                         "It hugs you with all four arms, and laughs when you don't understand why."),
    "static": ("Static", "Too much was lost between you. It waits by the ship until dawn, watching you with careful eyes, "
                         "and then it is gone. The sky keeps its secret."),
}


class Game:
    def __init__(self, seed: int | str | None = None):
        self.seed = seed if seed is not None else random.randrange(1, 10**6)
        self.lang = Language(self.seed)
        self.alien = Alien(self.lang, self.seed)
        self.book = Phrasebook(self.lang)
        r = random.Random(f"scene:{self.seed}")
        self.scene = []
        for oid, noun, qual, (lo, hi), fact, x, y in SCENE:
            q = qual or r.choice(COLORS)
            n = r.randint(lo, hi)
            label = english(M(subj=NP(noun, count=n if n > 1 else None, qual=q))).strip(".").lower().split(" ", 1)[1]
            self.scene.append({"id": oid, "noun": noun, "qual": q, "count": n, "fact": fact, "x": x, "y": y, "label": label})
        self.turn = 0
        self.rng = random.Random(f"turn:{self.seed}:0")
        self.log: list[dict] = []
        self.actions: list[list] = []
        self.scores: list[float] = []
        self.comprehension: list[bool] = []
        self.point_level: dict[str, int] = {}
        self.last_point: str | None = None
        self.corrections = 0
        self.missions = [cls(self) for cls in MISSIONS]
        self.mi = 0
        self.ending: dict | None = None
        self.out: list[dict] = []
        self.journal("story", f"A ship has come down in the valley. Something is climbing out. It calls itself {self.alien.name}.")
        self.mission.start()
        self.book.fresh = []

    # ------------------------------------------------------------------ plumbing
    @property
    def mission(self):
        return self.missions[min(self.mi, len(self.missions) - 1)]

    def emit(self, line: dict):
        line["turn"] = self.turn
        self.log.append(line)
        self.out.append(line)
        if line["speaker"] == "alien":
            self.book.hear(line["tokens"], self.turn)
            for word, strength, how in line.get("teach", []):
                self.book.evidence(word, self.turn, how, strength)

    def say(self, m: Meaning, **kw):
        self.emit(self.alien.say(m, **kw))

    def narrate(self, text: str):
        self.emit({"speaker": "narrator", "text": text})

    def journal(self, kind: str, text: str):
        self.book._log(self.turn, kind, text)

    def comprehend(self, ok: bool, first: bool):
        if first:
            self.comprehension.append(ok)

    def utterance_score(self, s: float, weight: int = 1):
        self.scores.extend([s] * weight)

    def act(self, kind: str, **kw) -> dict:
        if self.ending and kind != "noop":
            return self.response()
        self.actions.append([kind, kw])
        self.turn += 1
        self.rng = random.Random(f"turn:{self.seed}:{self.turn}")
        self.out, self.book.fresh = [], []
        getattr(self, "_" + kind)(**kw)
        if self.mission.done and self.mi < len(self.missions) - 1:
            self.mi += 1
            self.emit({"speaker": "system", "text": f"Mission {self.mi + 1} — {self.mission.title}",
                       "sub": self.mission.subtitle})
            self.mission.start()
        self.alien.tick()
        return self.response()

    # ------------------------------------------------------------------ actions
    def _point(self, obj: str):
        o = next((x for x in self.scene if x["id"] == obj), None)
        if o is None:
            return self.narrate("You point at nothing in particular.")
        self.teach_object(o, by_player=True)
        self.mission.on_point(o)

    def teach_object(self, o: dict, by_player: bool):
        lvl = self.point_level.get(o["id"], 0)
        self.point_level[o["id"]] = lvl + 1
        self.last_point = o["id"]
        noun, q, n, a = o["noun"], o["qual"], o["count"], self.alien
        who = "You point at" if by_player else f"{a.name} points at"
        if lvl == 0:
            m, teach, story = M(subj=NP(noun)), [(noun, 2, "it named it while you both looked at it")], \
                f"{who} the {o['label']}. {a.name} names it, slowly."
        elif lvl == 1:
            m, teach, story = M(subj=NP(noun, qual=q)), [(q, 1, a.mime(q).split(" ", 1)[1].rstrip("."))], \
                f"{who} the {o['label']} again. {a.mime(q)}"
        elif lvl == 2 and n > 1:
            m, teach, story = M(subj=NP(noun, count=n, qual=q)), [(_num(n), 1, f"it tapped the ground {n} times")], \
                f"{a.name} counts the {o['label']}, tapping the ground {n} times."
        else:
            m = o["fact"]
            verb = m.verb
            teach, story = [(verb, 1, a.mime(verb).split(" ", 1)[1].rstrip("."))], f"{a.mime(verb)}"
            if m.subj.head == "we" or (m.obj and m.obj.head == "we"):
                teach.append(("we", 1, "it drew a circle around itself and its ship"))
            if m.tense == "past":
                teach.append(("PAST", 1, "it pointed back over its shoulder, to before"))
                story += " Then it points back over its shoulder."
            if lvl >= 4 and lvl % 2 == 0:
                m, teach, story = M(subj=NP(noun, count=n if n > 1 else None, qual=q)), [], f"{who} the {o['label']}."
        a.feel(curiosity=-2 if by_player else 0, joy=8)
        self.say(m, gesture="point", point_at=o["id"], narration=story, teach=teach, skin=q if q in COLORS else None)

    def _say(self, text: str):
        text = text.strip()[:200]
        if not text:
            return
        p = self.lang.parse(text)
        self.emit({"speaker": "you", "text": text, "canonical": p.canonical,
                   "corrected": None if p.canonical or not p.understood else p.corrected, "unknown": p.unknown})
        if not p.understood:
            if self.mission.on_utterance(p, 0.0):
                self.utterance_score(0.4 if any(LEXICON[w].cat == "dir" for w in p.words) else 0.0)
                return
            self.utterance_score(0.0)
            noise = any(t in ENGLISH_HINTS for t in self.lang.tokenize(text))
            self.alien.baffled(noise)
            self.say(M(subj=NP("it"), obj=NP("what"), q=True), gesture="tilt",
                     narration=self.alien.narrate("english" if noise else "confused", self.rng),
                     teach=[("what", 1, "it turned its palms up, asking")])
            return
        score = 1.0 if p.canonical else 0.6
        self.utterance_score(score)
        self.alien.understood(score, p.words)
        for w in set(p.words):
            self.book.evidence(w, self.turn, "it understood you when you used it")
        if not p.canonical:
            self.corrections += 1
            if self.corrections >= 2:
                self.book.discover_grammar("order", self.turn, "it kept rearranging your sentences the same way")
        if self.mission.on_utterance(p, score):
            return
        self.reply(p, score)

    def reply(self, p, score):
        """Free conversation: the alien answers, mirrors, and corrects like a parent."""
        m, a = p.meaning, self.alien
        if m.intj in ("hello", "goodbye") and not m.verb:
            return self.say(M(intj=m.intj), gesture="wave", narration=a.narrate("greet", self.rng))
        if m.intj == "thanks":
            return self.say(M(intj="yes"), gesture="bow", narration=f"{a.name} bows in return.")
        if m.obj and m.obj.head == "what" and self.last_point:
            return self.teach_object(next(o for o in self.scene if o["id"] == self.last_point), by_player=False)
        if not p.canonical:
            return self.say(p.meaning, gesture="nod", slow=True, narration=a.narrate("correct", self.rng))
        if m.q and m.verb:  # a real question: answer yes or no, plausibly, in full
            return self.say(Meaning(intj="yes", subj=NP("i") if m.subj and m.subj.head == "you" else m.subj, verb=m.verb,
                                    obj=m.obj, tense=m.tense, neg=m.neg), gesture="nod", narration=a.narrate("praise", self.rng))
        self.say(M(intj="yes"), gesture="nod", narration=a.narrate("praise", self.rng))

    def _guess(self, form: str, meaning: str):
        if form not in self.lang.surface:
            return self.narrate("That isn't a word you've heard.")
        word = self.lang.surface[form][0]
        if word not in self.book.entries:
            return self.narrate("You haven't heard that word yet.")
        was = self.book.confirmed(word)
        a = self.alien
        self.emit({"speaker": "you", "text": f"(you act out '{meaning}' and say '{form}')", "mime": True})
        if self.book.guess(word, meaning, self.turn):
            a.feel(trust=1.5, joy=25, curiosity=3)
            self.say(M(intj="yes"), gesture="nod", narration=a.narrate("praise", self.rng),
                     teach=[("yes", 1, "it nodded its whole body")])
        else:
            if was:
                return self.say(M(intj="no"), gesture="shake", narration=f"{a.name} shakes its head; you already knew better.")
            a.feel(patience=-3)
            self.say(M(intj="no", subj=NP(word)) if LEXICON[word].cat in ("noun", "pron") else M(intj="no"), gesture="shake",
                     narration=a.narrate("wrong", self.rng) + " Then: " + a.mime(word),
                     teach=[("no", 1, "it shook its head"), (word, 1, "it acted the word out for you")])

    def _repeat(self):
        last = next((l for l in reversed(self.log) if l["speaker"] == "alien"), None)
        if not last:
            return
        self.alien.feel(patience=-3)
        line = dict(last, slow=True, teach=[], narration=self.alien.narrate("repeat", self.rng))
        if self.alien.patience < 25:
            line["narration"] = self.alien.narrate("frustrated", self.rng) + " But it repeats itself, slowly."
        self.emit(line)

    def _idle(self):
        """Nothing has happened for a while: the alien takes the initiative and teaches."""
        if self.mission.nudge():
            return
        fresh = [o for o in self.scene if self.point_level.get(o["id"], 0) == 0]
        pool = fresh or sorted(self.scene, key=lambda o: self.point_level.get(o["id"], 0))[:3]
        self.teach_object(self.rng.choice(pool), by_player=False)

    def _offer(self, items: list):
        self.mission.on_offer(items or [])

    def _choose(self, index: int):
        self.mission.on_choose(int(index))

    def _move(self, dir: str):
        self.mission.on_move(dir)

    # ------------------------------------------------------------------ scoring & endings
    def fluency(self) -> int:
        conf = len(self.book.confirmed_words)
        proven = len(self.alien.proven)
        prod = mean(self.scores) if self.scores else 0.0
        comp = mean(self.comprehension) if self.comprehension else 0.0
        return round(100 * (0.2 * min(1, conf / 45) + 0.2 * min(1, proven / 20) + 0.3 * prod + 0.3 * comp))

    @staticmethod
    def grade(f: int) -> str:
        return next(g for t, g in ((90, "S"), (80, "A"), (65, "B"), (50, "C"), (0, "D")) if f >= t)

    def finish(self):
        f, t = self.fluency(), round(self.alien.trust)
        q = self.missions[-1]
        key = ("kin" if q.stance is not False else "envoy") if f >= 65 and t >= 65 else \
            "envoy" if f >= 65 else "gesture" if t >= 65 else "static"
        gift = self.lang.proper_name(random.Random(f"gift:{self.seed}"), 2).capitalize()
        title, text = ENDINGS[key]
        self.ending = {"key": key, "title": title, "text": text.format(gift=gift), "fluency": f, "trust": t,
                       "grade": self.grade(f), "words": len(self.book.confirmed_words), "turns": self.turn,
                       "answer": q.answer, "answer_en": q.answer_en, "question_en": english(q.q), "language": self.lang.name, "alien": self.alien.name, "seed": self.seed,
                       "gift_name": gift if key == "kin" else None}
        if key == "kin":
            self.say(M(subj=NP("you"), obj=NP("friend")), gesture="celebrate",
                     narration=f"{self.alien.name} touches your chest and speaks your new name: {gift}.")
        self.journal("ending", f"Ending — {title}. Fluency {f} ({self.grade(f)}), trust {t}.")

    # ------------------------------------------------------------------ views
    def public_line(self, l: dict) -> dict:
        if l["speaker"] != "alien":
            return {k: v for k, v in l.items()}
        toks = []
        for t in l["tokens"]:
            gloss, status = self.book.gloss_for(t["word"])
            if status == "confirmed" and t["form"] != self.lang.forms[t["word"]]:
                gloss = t["gloss"] if self.book.grammar["plural"] else gloss + "(+)"
            toks.append({"form": t["form"], "gloss": gloss, "status": status})
        known = all(x["status"] == "confirmed" for x in toks)
        return {"speaker": "alien", "text": l["text"], "slow_text": l["slow_text"], "slow": l["slow"], "tokens": toks,
                "english": l["english"] if known else None, "gesture": l["gesture"], "narration": l["narration"],
                "point_at": l["point_at"], "skin": l["skin"], "mood": l["mood"], "turn": l["turn"]}

    def state(self) -> dict:
        ms = self.mission
        return {
            "seed": self.seed, "turn": self.turn,
            "alien": self.alien.to_public(),
            "language": {"name": self.lang.name, "sounds": self.lang.phon.consonants + self.lang.phon.vowels},
            "scene": [{k: o[k] for k in ("id", "x", "y", "count")} | {"icon": o["noun"], "color": o["qual"] if o["qual"] in COLORS else None}
                      for o in self.scene],
            "phrasebook": self.book.public(),
            "journal": self.book.journal[-80:],
            "mission": {"index": self.mi, "title": ms.title, "subtitle": ms.subtitle, "goals": ms.goals(), "ui": ms.ui(),
                        "done": ms.done},
            "missions": [{"title": x.title, "done": x.done} for x in self.missions],
            "scores": {"fluency": self.fluency(), "trust": round(self.alien.trust), "words": len(self.book.confirmed_words),
                       "heard": len(self.book.entries), "grade": self.grade(self.fluency())},
            "log": [self.public_line(l) for l in self.log[-60:]],
            "ending": self.ending,
        }

    def response(self) -> dict:
        return {"lines": [self.public_line(l) for l in self.out], "discoveries": list(self.book.fresh), "state": self.state()}

    def save(self) -> dict:
        return {"version": 1, "seed": self.seed, "actions": self.actions}

    @classmethod
    def load(cls, data: dict) -> "Game":
        g = cls(data["seed"])
        for kind, kw in data.get("actions", []):
            g.act(kind, **kw)
        return g


def _num(n: int) -> str:
    return ["", "one", "two", "three", "four", "five"][n]


def normalize_seed(raw) -> int | str:
    if raw is None or str(raw).strip() == "":
        return random.randrange(1, 10**6)
    s = str(raw).strip()
    return int(s) if re.fullmatch(r"-?\d{1,12}", s) else s[:40]
