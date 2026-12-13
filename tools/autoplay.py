"""Headless auto-player: a fair learner that plays FIRST CONTACT start to finish.

It only "understands" alien words its phrasebook has revealed (confirmed or a hunch),
and only uses the grammar once it has noticed the word order. It never reads the
language's internals to decode anything it hasn't learned.

    python -m tools.autoplay 42 --verbose
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contact.game import Game  # noqa: E402
from contact.language import NP, Meaning  # noqa: E402
from contact.missions import DIRS, _bfs, _imperative  # noqa: E402

SECONDS_PER_ACTION = 9  # a deliberately slow human: read, think, click


class Learner:
    def __init__(self, seed, verbose=False, skill=1.0):
        import random
        self.g = Game(seed)
        self.skill, self.r = skill, random.Random(f"learner:{seed}:{skill}")
        self.verbose = verbose
        self.first10 = None
        self.state = self.g.state()

    # ---------------------------------------------------------------- knowledge
    def knows(self, word):
        e = self.g.book.entries.get(word)
        return bool(e) and e["status"] in ("confirmed", "hunch")

    def form(self, word):
        return self.g.lang.forms[word] if self.knows(word) else None

    def understand(self, line):
        """Decode an alien line only if every word in it is known."""
        if line and all(self.knows(self.g.lang.surface[t["form"]][0]) for t in line["tokens"]):
            return self.g.lang.parse(line["text"]).meaning
        return None

    def speak(self, m: Meaning):
        words = [w for w in (m.intj, m.subj and m.subj.head, m.verb, m.obj and m.obj.head, m.dir,
                             m.obj and m.obj.qual, m.obj and m.obj.count and ["", "one", "two", "three", "four", "five"][m.obj.count],
                             "NEG" if m.neg else None, {"past": "PAST", "future": "FUT"}.get(m.tense)) if w]
        if all(self.knows(w) for w in words) and self.g.book.grammar["order"]:
            return self.do("say", text=self.g.lang.text(m))
        # no grammar yet: string known words together in English order
        return self.do("say", text=" ".join(self.form(w) or "" for w in words).strip() or "?")

    def last_alien(self):
        return next((l for l in reversed(self.state["log"]) if l["speaker"] == "alien"), None)

    def raw_last_alien(self):
        return next((l for l in reversed(self.g.log) if l["speaker"] == "alien"), None)

    def do(self, kind, **kw):
        r = self.g.act(kind, **kw)
        self.state = r["state"]
        if self.first10 is None and self.state["scores"]["words"] >= 10:
            self.first10 = self.g.turn
        if self.verbose:
            for l in r["lines"]:
                if l["speaker"] == "alien":
                    print(f"   ALIEN  {l['text']:<38} | {' '.join(t['gloss'] or '???' for t in l['tokens'])}")
                elif l["speaker"] == "you":
                    fix = f"   (corrected → {l['corrected']})" if l.get("corrected") else ""
                    print(f"   YOU    {l['text']}{fix}")
                elif l["speaker"] == "system":
                    print(f"\n== {l['text']} ==")
            for d in r["discoveries"]:
                if d["kind"] in ("learned", "grammar", "mission", "ending"):
                    print(f"     * {d['text']}")
        return r

    # ---------------------------------------------------------------- missions
    def play(self, max_turns=400):
        g = self.g
        while not g.ending and g.turn < max_turns:
            ui = self.state["mission"]["ui"]
            if self.r.random() > self.skill:
                self.blunder(ui)
            else:
                getattr(self, "m_" + g.mission.key)(ui)
        return self.summary()

    def m_first_words(self, ui):
        g, ms = self.g, self.g.mission
        if not ms.greeted and self.knows("hello"):
            return self.speak(Meaning(intj="hello"))
        unnamed = [o for o in g.scene if not g.book.confirmed(o["noun"])]
        if ui["mode"] == "quiz":
            obj = next(o for o in g.scene if o["id"] == ui["target"])
            return self.do("say", text=self.form(obj["noun"]) or "?")
        if unnamed:
            return self.do("point", obj=unnamed[0]["id"])
        return self.do("idle")

    def m_trade(self, ui):
        g, ms = self.g, self.g.mission
        if ui["mode"] == "ask":
            want = ms.goods[0]
            return self.speak(Meaning(subj=NP("i"), verb="want", obj=want))
        line = next(l for l in reversed(g.log) if l["speaker"] == "alien" and l["meaning"].verb == "want")
        m = self.understand(line)
        inv = ms.inventory
        if m and m.obj:
            np = m.obj
        else:  # partial understanding: use every word it does know, guess the rest
            known = [g.lang.surface[t["form"]][0] for t in line["tokens"] if self.knows(g.lang.surface[t["form"]][0])]
            nouns = [w for w in known if w in {"stone", "fruit", "crystal", "flower"}]
            nums = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
            count = next((nums[w] for w in known if w in nums), 1 + ms.tries % 3)
            qual = next((w for w in known if w in {"red", "blue", "green", "gold"}), None)
            np = NP(nouns[0] if nouns else inv[ms.tries % len(inv)]["noun"], count=count, qual=qual)
        item = next((x for x in inv if x["noun"] == np.head and x["count"] and (np.qual is None or x["qual"] == np.qual)), inv[0])
        return self.do("offer", items=[{"key": item["key"], "count": np.count or 1}])

    def m_warning(self, ui):
        if ui["mode"] != "choice":
            return self.do("idle")
        ms = self.g.mission
        target = ms.rounds[ms.i][1]
        line = next(l for l in reversed(self.g.log) if l["speaker"] == "alien" and l["meaning"] == target)
        m = self.understand(line)
        idx = ui["choices"].index(_imperative(m)) if m and _imperative(m) in ui["choices"] else ms.tries % 4
        return self.do("choose", index=idx)

    def m_rescue(self, ui):
        g = self.g
        if ui["phase"] == "follow":
            line = self.raw_last_alien()
            m = self.understand(line)
            d = m.dir if m and m.dir else list(DIRS)[g.mission.tries % 4]
            return self.do("move", dir=d)
        walls = {(y, x) for y, row in enumerate(ui["grid"]) for x, c in enumerate(row) if c == "#"}
        here, child = tuple(ui["alien"]), tuple(ui["child"])
        for d, (dy, dx) in DIRS.items():
            n = (here[0] + dy, here[1] + dx)
            dist = _bfs(walls, child)
            if n in dist and dist[n] < dist.get(here, 99):
                return self.speak(Meaning(subj=NP("you"), verb="go", dir=d))
        return self.do("idle")

    def m_question(self, ui):
        ms = self.g.mission
        m = self.understand(next(l for l in reversed(self.g.log) if l["speaker"] == "alien" and l["meaning"] == ms.q))
        if m:
            return self.speak(Meaning(subj=NP("i"), verb=m.verb, obj=NP("you"), tense=m.tense, neg=ms.neg_is_yes))
        return self.speak(Meaning(intj="yes"))

    def blunder(self, ui):
        """A careless human: random clicks, English, scrambled words."""
        mode, r = ui.get("mode"), self.r
        if mode == "trade":
            it = r.choice(ui["inventory"])
            return self.do("offer", items=[{"key": it["key"], "count": r.randint(1, 3)}])
        if mode == "choice":
            return self.do("choose", index=r.randrange(4))
        if mode == "map" and ui["phase"] == "follow":
            return self.do("move", dir=r.choice(list(DIRS)))
        known = [e["form"] for e in self.g.book.entries.values()]
        return self.do("say", text=r.choice(["hello friend what is this", " ".join(r.sample(known, min(3, len(known))))]))

    def summary(self):
        g = self.g
        return {"seed": g.seed, "language": g.lang.name, "alien": f"{g.alien.name}, {g.alien.title}", "turns": g.turn,
                "first_10_words_turn": self.first10, "first_10_words_seconds": (self.first10 or 0) * SECONDS_PER_ACTION,
                "missions": [m.done for m in g.missions], "comprehension_first_try": f"{sum(g.comprehension)}/{len(g.comprehension)}",
                "words_confirmed": len(g.book.confirmed_words), "words_heard": len(g.book.entries),
                "grammar_found": [k for k, v in g.book.grammar.items() if v], "ending": g.ending}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seeds", nargs="*", default=["42"])
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--skill", type=float, default=1.0, help="1.0 = careful learner, 0.5 = careless")
    a = ap.parse_args()
    for s in a.seeds:
        r = Learner(int(s) if s.lstrip("-").isdigit() else s, a.verbose, a.skill).play()
        e = r.pop("ending") or {}
        print(f"\nseed {r['seed']}: {r['language']} — {r['alien']}")
        for k, v in r.items():
            if k not in ("seed", "language", "alien"):
                print(f"  {k:<26} {v}")
        print(f"  ENDING: {e.get('title')} | fluency {e.get('fluency')} ({e.get('grade')}) | trust {e.get('trust')}")
        print(f"          {e.get('text')}\n          final answer: {e.get('answer')}")


if __name__ == "__main__":
    main()
