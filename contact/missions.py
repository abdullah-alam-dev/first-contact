"""Five escalating missions. Each one only succeeds through real communication:
comprehension (decode what the alien says) and production (say it in its language)."""
from __future__ import annotations

import random
from collections import deque

from .language import NP, Meaning, english

M = Meaning
DIRS = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}


class Mission:
    key = title = subtitle = ""

    def __init__(self, game):
        self.g = game
        self.done = False
        self.rng = random.Random(f"mission:{game.seed}:{self.key}")

    @property
    def a(self):
        return self.g.alien

    def start(self): ...
    def goals(self) -> list[dict]: return []
    def ui(self) -> dict: return {"mode": "free"}
    def on_point(self, obj: dict): ...
    def on_utterance(self, p, score: float) -> bool: return False
    def on_offer(self, items: list[dict]): self.g.narrate("It isn't asking for anything right now.")
    def on_choose(self, index: int): self.g.narrate("There is nothing to choose right now.")
    def on_move(self, d: str): self.g.narrate("There is nowhere to go right now.")
    def nudge(self) -> bool: return False

    def complete(self, text: str):
        self.done = True
        self.a.feel(trust=6, fear=-15, joy=60, patience=20)
        self.g.journal("mission", f"Mission complete — {self.title}. {text}")


def _heads(m: Meaning) -> list[str]:
    return [np.head for np in (m.subj, m.obj) if np]


# ----------------------------------------------------------------------------- 1
class FirstWords(Mission):
    key, title = "first_words", "First Words"
    subtitle = "It raised a hand toward you. Say something back."

    def __init__(self, game):
        super().__init__(game)
        self.greeted, self.named, self.asked, self.right, self.target = False, set(), [], 0, None

    def start(self):
        g = self.g
        g.say(M(intj="hello"), gesture="wave", narration=self.a.narrate("greet", g.rng),
              teach=[("hello", 1, "it waved every time it said it")])

    def goals(self):
        return [{"text": "Return its greeting", "done": self.greeted},
                {"text": "Point at things and learn their names", "done": len(self.named) >= 4,
                 "progress": [min(4, len(self.named)), 4]},
                {"text": "Answer when it asks what something is", "done": self.right >= 3,
                 "progress": [self.right, 3]}]

    def ui(self):
        return {"mode": "quiz" if self.target else "free", "target": self.target and self.target["id"]}

    def on_point(self, obj):
        if self.g.book.confirmed(obj["noun"]):
            self.named.add(obj["noun"])
        self._maybe_quiz()

    def _maybe_quiz(self):
        if self.greeted and len(self.named) >= 4 and not self.target and not self.done:
            pool = [o for o in self.g.scene if self.g.book.confirmed(o["noun"]) and o["id"] not in self.asked]
            self.target = self.rng.choice(pool or self.g.scene)
            self.asked.append(self.target["id"])
            self._ask()

    def _ask(self, slow=False):
        self.g.say(M(subj=NP("it"), obj=NP("what"), q=True), gesture="point", point_at=self.target["id"], slow=slow,
                   narration=f"{self.a.name} points at the {self.target['label']}, tilts its head and waits, palms up.",
                   teach=[("Q", 1, "its voice rose and it tilted its head, waiting"), ("it", 1, "it pointed at the thing"),
                          ("what", 1, "it turned its palms up, asking")])

    def on_utterance(self, p, score):
        g, m = self.g, p.meaning
        if not self.greeted and m.intj == "hello":
            self.greeted = True
            self.a.feel(trust=4, joy=50)
            g.say(M(intj="hello"), gesture="celebrate", narration=self.a.narrate("delight", g.rng),
                  teach=[("hello", 1, "it waved back at you, overjoyed")])
            g.journal("story", f"First contact. {self.a.name} answered your greeting.")
            self._maybe_quiz()
            return True
        if self.target and not m.empty:
            noun = self.target["noun"]
            if noun in _heads(m):
                self.right += 1
                self.a.feel(trust=2, joy=45)
                g.say(M(intj="yes", subj=NP(noun)), gesture="nod", narration=self.a.narrate("praise", g.rng),
                      teach=[("yes", 1, "it nodded its whole body as it said it")])
                self.target = None
                if self.right >= 3:
                    self.complete("You and it share a handful of words.")
                else:
                    self._maybe_quiz()
            else:
                self.a.feel(patience=-6, trust=-2)
                g.say(M(intj="no", subj=NP("it"), obj=NP(noun)), gesture="shake", slow=True, point_at=self.target["id"],
                      narration=self.a.narrate("wrong", g.rng) + f" It points at the {self.target['label']} again.",
                      teach=[("no", 1, "it shook its head as it said it")])
            return True
        return False

    def nudge(self):
        if not self.greeted:
            self.g.say(M(intj="hello"), gesture="wave", slow=True, narration=self.a.narrate("greet", self.g.rng),
                       teach=[("hello", 1, "it waved every time it said it")])
            return True
        if self.target:
            self._ask(slow=True)
            return True
        return False


# ----------------------------------------------------------------------------- 2
class Trade(Mission):
    key, title = "trade", "The Trade"
    subtitle = "It wants something from your satchel. Give it exactly what it asks for."

    def __init__(self, game):
        super().__init__(game)
        r = self.rng
        colors = ["red", "blue", "green", "gold"]
        self.inventory = []
        for noun in ("stone", "fruit", "crystal", "flower"):
            for c in r.sample(colors, 2):
                self.inventory.append({"key": f"{noun}-{c}", "noun": noun, "qual": c, "count": r.randint(3, 5)})
        # three different kinds of thing, so no request can be starved by an earlier one
        picks = [r.choice([x for x in self.inventory if x["noun"] == n]) for n in r.sample(["stone", "fruit", "crystal", "flower"], 3)]
        self.requests = [NP(picks[0]["noun"]),
                         NP(picks[1]["noun"], count=r.randint(2, 3)),
                         NP(picks[2]["noun"], count=r.randint(2, 3), qual=picks[2]["qual"])]
        goods = [("light", None), ("rope", r.choice(colors)), ("crystal", r.choice(colors))]
        self.goods = [NP(n, qual=q) for n, q in goods]
        self.i, self.tries, self.phase = 0, 0, "give"

    def start(self):
        g, a = self.g, self.a
        g.narrate(f"{a.name} unrolls a woven mat and lays out its treasures. It eyes your satchel, then you.")
        for n in (1, 2, 3):
            g.say(M(subj=NP("stone", count=n)), gesture="tap", narration=f"{a.name} lays down stones, counting: it {_tap(n)}.",
                  teach=[(_num(n), 1, f"it {_tap(n)} as it said it"), ("stone", 2, "it laid the stones down as it named them")])
        g.say(M(subj=NP("i"), verb="want", obj=NP("fruit")), gesture="reach",
              narration=f"{a.name} reaches toward a fruit, fingers grasping at the air.",
              teach=[("want", 1, "it reached out, grasping, every time"), ("i", 1, "it pressed a hand to its chest")])
        self._request()

    def _request(self, slow=False):
        self.g.say(M(subj=NP("i"), verb="want", obj=self.requests[self.i]), gesture="reach", slow=slow,
                   narration=f"{self.a.name} holds out an open palm toward your satchel.",
                   teach=[("want", 1, "it reached out, grasping, every time")])

    def goals(self):
        return [{"text": "Give it exactly what it asks for", "done": self.i >= 3, "progress": [self.i, 3]},
                {"text": "Ask for something of its own — in its language", "done": self.done}]

    def ui(self):
        return {"mode": "trade" if self.phase == "give" else "ask",
                "inventory": [{"key": it["key"], "count": it["count"], "icon": it["noun"], "color": it["qual"]} for it in self.inventory],
                "goods": [{"icon": np.head, "color": np.qual} for np in self.goods] if self.phase == "ask" else []}

    def on_offer(self, items):
        g, req = self.g, self.requests[self.i]
        if self.phase != "give":
            return g.narrate(f"{self.a.name} pushes the offering back gently. The trade is done; it wants to hear you ask.")
        offered = {}
        for it in items:
            inv = next((x for x in self.inventory if x["key"] == it.get("key")), None)
            n = min(inv["count"], int(it.get("count", 0))) if inv else 0
            if n > 0:
                offered[(inv["noun"], inv["qual"])] = n
        total = sum(offered.values())
        nouns = {n for n, _ in offered}
        quals = {q for _, q in offered}
        want = req.count or 1
        ok = nouns == {req.head} and total == want and (req.qual is None or quals == {req.qual})
        g.comprehend(ok, first=self.tries == 0)
        self.tries += 1
        if ok:
            for (n, q), c in offered.items():
                inv = next(x for x in self.inventory if x["noun"] == n and x["qual"] == q)
                inv["count"] -= c
            self.a.feel(trust=3, joy=50)
            g.say(M(intj="thanks"), gesture="bow", narration=f"{self.a.name} takes them and bows low, fronds sweeping the ground.",
                  teach=[("thanks", 1, "it bowed low each time it said it")])
            self.i, self.tries = self.i + 1, 0
            if self.i < 3:
                self._request()
            else:
                self.phase = "ask"
                g.narrate(f"{self.a.name} pushes its own treasures toward you, naming each one as it sets it down.")
                self._show_goods()
                g.say(M(subj=NP("you"), verb="want", obj=NP("what"), q=True), gesture="tilt",
                      narration=f"{self.a.name} points at you, then at its treasures, and tilts its head.",
                      teach=[("you", 1, "it pointed straight at you"), ("Q", 1, "its voice rose, asking")])
            return
        self.a.feel(patience=-8, trust=-4)
        teach, hint = [("no", 1, "it shook its head as it said it")], []
        if nouns != {req.head}:
            teach.append((req.head, 1, "it pointed at one in the scene"))
            hint.append(f"It points at the {req.head} in your satchel.")
        if total != want and req.count:
            teach.append((_num(want), 1, f"it {_tap(want)} as it said it"))
            hint.append(f"It {_tap(want)}.")
        if req.qual and quals != {req.qual}:
            teach.append((req.qual, 1, f"its skin turned {req.qual} as it said it"))
            hint.append(f"Its skin ripples {req.qual}.")
        g.say(M(intj="no"), gesture="shake", narration=self.a.narrate("wrong", g.rng) + " " + " ".join(hint), teach=teach,
              skin=req.qual)
        self._request(slow=True)

    def _show_goods(self):
        for np in self.goods:
            self.g.say(M(subj=np), gesture="point", narration=f"{self.a.name} lifts it up for you to see.",
                       teach=[(np.head, 2, "it held it up and named it")] + ([(np.qual, 1, f"its skin turned {np.qual}")] if np.qual else []),
                       skin=np.qual)

    def on_utterance(self, p, score):
        if self.phase != "ask":
            return False
        g, m = self.g, p.meaning
        heads = _heads(m)
        match = [np for np in self.goods if np.head in heads]
        if not match:
            if not m.empty:
                g.say(M(intj="no"), gesture="shake", narration=f"{self.a.name} gestures at its three treasures, waiting.")
                self._show_goods()
                return True
            return False
        want_q = m.subj.qual if m.subj and m.subj.head != "i" else (m.obj.qual if m.obj else None)
        pick = next((np for np in match if np.qual == want_q), match[0])
        if m.verb != "want":
            g.say(M(subj=NP("you"), verb="want", obj=pick), gesture="nod", slow=True,
                  narration=f"{self.a.name} offers you the whole sentence, slowly, like a gift.")
        g.say(M(subj=NP("i"), verb="give", obj=pick), gesture="give",
              narration=f"{self.a.name} places the {english(M(subj=pick)).strip('.').lower()} in your hands.",
              teach=[("give", 1, "it held out an open palm and handed it over")])
        self.complete("A fair trade, spoken in its tongue.")
        return True

    def nudge(self):
        if self.phase == "give":
            self._request(slow=True)
        else:
            self.g.say(M(subj=NP("you"), verb="want", obj=NP("what"), q=True), gesture="tilt", slow=True)
        return True


def _num(n: int) -> str:
    return ["", "one", "two", "three", "four", "five"][n]


def _tap(n: int) -> str:
    return {1: "taps the ground once", 2: "taps the ground twice"}.get(n, f"taps the ground {_num(n)} times")


# ----------------------------------------------------------------------------- 3
class Warning(Mission):
    key, title = "warning", "The Warning"
    subtitle = "Something is wrong. Understand what it is telling you — and act."

    def __init__(self, game):
        super().__init__(game)
        r = self.rng
        color = r.choice(["red", "blue", "green", "gold"])
        verb, obj = r.choice([("touch", NP("crystal", qual=color)), ("eat", NP("fruit", qual=color)),
                              ("drink", NP("water")), ("touch", NP("fire"))])
        hazard = M(subj=NP("you"), verb=verb, obj=obj, neg=True)
        other_obj = NP(obj.head, qual=r.choice([c for c in ("red", "blue", "green", "gold") if c != color])) if obj.qual \
            else NP(r.choice([n for n in ("stone", "flower", "rope") if n != obj.head]))
        other_verb = r.choice([v for v in ("eat", "drink", "touch", "throw", "hold") if v != verb])
        w1 = [hazard, M(subj=NP("you"), verb=verb, obj=obj), M(subj=NP("you"), verb=verb, obj=other_obj, neg=True),
              M(subj=NP("you"), verb=other_verb, obj=obj, neg=True)]
        d = r.choice(["inside", "away", "up", "down"])
        w2 = [M(subj=NP("we"), verb="run", dir=x) for x in ("inside", "away", "up", "down")]
        self.rounds = [(w1, hazard), (w2, M(subj=NP("we"), verb="run", dir=d))]
        self.order = [r.sample(range(4), 4) for _ in self.rounds]
        self.i, self.tries = 0, 0

    def start(self):
        g, a = self.g, self.a
        g.narrate("The ground shudders. Far off, something groans like a dying engine.")
        g.say(M(intj="careful"), gesture="stop", narration=f"{a.name} throws out an arm to stop you.",
              teach=[("careful", 1, "it threw out an arm to stop you")])
        g.say(M(subj=NP("i"), verb="eat", obj=NP("stone"), neg=True), gesture="shake",
              narration=f"{a.name} lifts a stone to its mouth, pretends to bite — then shakes its head hard.",
              teach=[("NEG", 1, "it shook its head while it spoke"), ("eat", 1, "it mimed biting")])
        g.say(M(subj=NP("fire"), verb="hurt", obj=NP("hand")), gesture="recoil",
              narration=f"{a.name} reaches toward the fire and jerks its hand back with a hiss.",
              teach=[("hurt", 1, "it jerked its hand back in pain"), ("hand", 1, "it held up its own hand")])
        self._warn()

    def _warn(self, slow=False):
        g = self.g
        if self.i == 1:
            g.say(M(subj=NP("storm"), verb="come", tense="future"), gesture="afraid", slow=slow,
                  narration=f"The sky curdles. {self.a.name} whirls its arms, roaring, then points forward at the horizon.",
                  teach=[("storm", 1, "it whirled its arms, roaring"), ("FUT", 1, "it pointed forward, toward the horizon")])
        self.a.feel(fear=12)
        g.say(self.rounds[self.i][1], gesture="afraid", slow=slow, narration=self.a.narrate("afraid", g.rng))

    def goals(self):
        return [{"text": "Heed its first warning", "done": self.i >= 1},
                {"text": "Survive the storm", "done": self.i >= 2}]

    def ui(self):
        if self.done:
            return {"mode": "free"}
        choices, _ = self.rounds[self.i]
        return {"mode": "choice", "prompt": "What do you do?",
                "choices": [_imperative(choices[j]) for j in self.order[self.i]]}

    def on_choose(self, index):
        g = self.g
        if self.done:
            return g.narrate("The danger has passed.")
        choices, right = self.rounds[self.i]
        chosen = choices[self.order[self.i][index]]
        ok = chosen == right
        g.comprehend(ok, first=self.tries == 0)
        self.tries += 1
        if ok:
            self.a.feel(trust=5, fear=-25, joy=40)
            g.say(M(intj="yes"), gesture="nod", narration=f"{self.a.name} sags with relief and squeezes your arm.",
                  teach=[("yes", 1, "it nodded its whole body")])
            self.i, self.tries = self.i + 1, 0
            if self.i >= 2:
                g.narrate("The storm tears past overhead, and is gone. In the silence, it is still holding your hand.")
                self.complete("You understood a warning in a language you did not know yesterday.")
            else:
                self._warn()
            return
        self.a.feel(fear=15, trust=-7, patience=-8)
        teach = [("no", 1, "it shook its head as it said it")]
        diff = []
        if chosen.neg != right.neg:
            teach.append(("NEG", 1, "it shook its head while it spoke"))
            diff.append(f"{self.a.name} shakes its head violently as it speaks.")
        if chosen.verb != right.verb:
            teach.append((right.verb, 1, "it acted it out"))
            diff.append(self.a.mime(right.verb))
        if chosen.obj != right.obj and right.obj:
            w = right.obj.qual if right.obj.qual and chosen.obj and chosen.obj.head == right.obj.head else right.obj.head
            teach.append((w, 1, "it showed you"))
            diff.append(self.a.mime(w))
        if chosen.dir != right.dir:
            teach.append((right.dir, 1, "it gestured the way"))
            diff.append(self.a.mime(right.dir))
        g.say(M(intj="no"), gesture="afraid", narration=self.a.narrate("afraid", g.rng) + " " + " ".join(diff), teach=teach)
        self._warn(slow=True)

    def nudge(self):
        if not self.done:
            self._warn(slow=True)
        return not self.done


def _imperative(m: Meaning) -> str:
    text = english(m).split(" ", 1)[1]  # drop the subject: "You don't touch..." -> "don't touch..."
    return text[0].upper() + text[1:]


# ----------------------------------------------------------------------------- 4
class Rescue(Mission):
    key, title = "rescue", "The Rescue"
    subtitle = "Its child is trapped in the canyon. Follow its directions — then guide it to the child."

    def __init__(self, game):
        super().__init__(game)
        r = self.rng
        while True:
            walls = {(y, x) for y in range(5) for x in range(5) if r.random() < 0.28} - {(0, 0)}
            dist = _bfs(walls, (0, 0))
            ledges = [c for c, d in dist.items() if 4 <= d <= 5]
            if not ledges:
                continue
            self.ledge = r.choice(ledges)
            d2 = _bfs(walls, self.ledge)
            kids = [c for c, d in d2.items() if d >= 4 and c[0] != self.ledge[0] and c[1] != self.ledge[1]]
            if kids:
                self.child = r.choice(kids)
                break
        self.walls = walls
        self.path = _path(walls, (0, 0), self.ledge)
        self.you, self.it, self.step, self.tries, self.phase = (0, 0), self.ledge, 0, 0, "follow"

    def start(self):
        g, a = self.g, self.a
        g.narrate(f"A thin cry rises from the canyon. {a.name} goes rigid, every frond standing on end.")
        g.say(M(subj=NP("child"), verb="fear"), gesture="afraid",
              narration=f"{a.name} holds a hand low, at the height of a small one, then cowers and covers its eyes.",
              teach=[("child", 1, "it held a hand low, at a small one's height"), ("fear", 1, "it cowered, covering its eyes")])
        g.say(M(intj="please", subj=NP("you"), verb="help", obj=NP("i")), gesture="plead",
              narration=f"{a.name} presses its palms together, then lifts an invisible weight, looking at you.",
              teach=[("please", 1, "it pressed its palms together, pleading"), ("help", 1, "it mimed lifting together")])
        for d in DIRS:
            g.say(M(subj=NP("i"), verb="go", dir=d), gesture="dir-" + d, narration=a.mime(d),
                  teach=[(d, 1, "it swept an arm that way as it spoke")])
        self._instruct()

    def _instruct(self, slow=False):
        d = self._next_dir()
        self.g.say(M(subj=NP("you"), verb="go", dir=d), gesture="call", slow=slow,
                   narration=f"{self.a.name} calls down to you from the ridge.",
                   teach=[("go", 1, "every time it said it, you were meant to move")])

    def _next_dir(self):
        (y1, x1), (y2, x2) = self.path[self.step], self.path[self.step + 1]
        return next(k for k, v in DIRS.items() if v == (y2 - y1, x2 - x1))

    def goals(self):
        return [{"text": "Follow its directions down to the ledge", "done": self.phase != "follow",
                 "progress": [self.step, len(self.path) - 1]},
                {"text": "Tell it, in its language, how to reach the child", "done": self.done}]

    def ui(self):
        grid = ["".join("#" if (y, x) in self.walls else "." for x in range(5)) for y in range(5)]
        return {"mode": "map", "phase": self.phase, "grid": grid, "you": self.you, "alien": self.it,
                "child": self.child if self.phase == "guide" else None, "ledge": self.ledge}

    def on_move(self, d):
        g = self.g
        if self.phase != "follow":
            return g.narrate("You are on the ledge. It cannot see the child — only you can. Tell it where to go.")
        right = self._next_dir()
        ok = d == right
        g.comprehend(ok, first=self.tries == 0)
        self.tries += 1
        if ok:
            self.step, self.tries = self.step + 1, 0
            self.you = self.path[self.step]
            g.book.evidence(right, g.turn, "you moved that way and it hummed approval")
            if self.step == len(self.path) - 1:
                self.phase = "guide"
                self.a.feel(trust=5, joy=30)
                g.narrate(f"You reach the ledge. Far below, you see the child, curled and shaking. {self.a.name} climbs "
                          "down beside you, but the rocks hide the child from its eyes. It looks to you.")
                g.say(M(subj=NP("you"), verb="see", obj=NP("child"), q=True), gesture="plead",
                      teach=[("see", 1, "it pointed at its own huge eyes")])
            else:
                self._instruct()
            return
        self.a.feel(patience=-6, fear=4, trust=-3)
        g.say(M(intj="no", subj=NP("you"), verb="go", dir=right), gesture="point", slow=True,
              narration=self.a.narrate("wrong", g.rng) + " " + self.a.mime(right),
              teach=[(right, 1, "it gestured the way"), ("no", 1, "it shook its head")])

    def on_utterance(self, p, score):
        if self.phase != "guide":
            return False
        g, m = self.g, p.meaning
        d = m.dir or next((w for w in p.words if w in DIRS), None)
        if d not in DIRS:
            if m.empty:
                return False
            g.say(M(subj=NP("it"), obj=NP("what"), q=True), gesture="tilt", narration=f"{self.a.name} waits for a direction, frozen on the rock face.")
            return True
        if m.verb not in ("go", "run", "come"):
            g.say(M(subj=NP("i"), verb="go", dir=d, q=True), gesture="tilt", slow=True,
                  narration=f"{self.a.name} checks: it repeats your direction as a full sentence.")
        dy, dx = DIRS[d]
        ny, nx = self.it[0] + dy, self.it[1] + dx
        if not (0 <= ny < 5 and 0 <= nx < 5) or (ny, nx) in self.walls:
            self.a.feel(patience=-5, trust=-2)
            g.say(M(intj="no", subj=NP("stone")), gesture="shake",
                  narration=f"{self.a.name} bumps against solid rock and looks up at you, lost.")
            return True
        self.it = (ny, nx)
        if self.it == self.child:
            g.say(M(subj=NP("i"), verb="find", obj=NP("child"), tense="past"), gesture="celebrate",
                  narration=f"{self.a.name} folds the child into all four arms. The two of them glow like a sunrise.",
                  teach=[("find", 1, "it pounced on the child, joyous"), ("PAST", 1, "it was already done")])
            self.a.feel(trust=6)
            self.complete("You guided it through the dark with its own words.")
        else:
            g.say(M(intj="yes"), gesture="nod", narration=f"{self.a.name} edges {d}ward along the rock.")
        return True

    def nudge(self):
        if self.phase == "follow":
            self._instruct(slow=True)
        else:
            self.g.say(M(subj=NP("you"), verb="see", obj=NP("child"), q=True), gesture="plead", slow=True)
        return True


def _bfs(walls, start):
    dist, q = {start: 0}, deque([start])
    while q:
        y, x = q.popleft()
        for dy, dx in DIRS.values():
            n = (y + dy, x + dx)
            if 0 <= n[0] < 5 and 0 <= n[1] < 5 and n not in walls and n not in dist:
                dist[n] = dist[(y, x)] + 1
                q.append(n)
    return dist


def _path(walls, a, b):
    prev, q = {a: None}, deque([a])
    while q:
        c = q.popleft()
        for dy, dx in DIRS.values():
            n = (c[0] + dy, c[1] + dx)
            if 0 <= n[0] < 5 and 0 <= n[1] < 5 and n not in walls and n not in prev:
                prev[n] = c
                q.append(n)
    out = [b]
    while prev[out[-1]] is not None:
        out.append(prev[out[-1]])
    return out[::-1]


# ----------------------------------------------------------------------------- 5
QUESTIONS = [  # verb, tense, a positive answer is negated?, how the alien teaches the verb
    ("remember", "future", False, "remembers"),
    ("follow", "future", False, "follows"),
    ("fear", "present", True, "fears"),
]


class Question(Mission):
    key, title = "question", "The Question"
    subtitle = "It has one thing left to ask you. Answer in its language."

    def __init__(self, game):
        super().__init__(game)
        self.verb, self.tense, self.neg_is_yes, _ = self.rng.choice(QUESTIONS)
        self.q = M(subj=NP("you"), verb=self.verb, obj=NP("we"), tense=self.tense, q=True)
        self.tries, self.best, self.answer, self.stance, self.answer_en = 0, 0.0, None, None, None

    def start(self):
        g, a = self.g, self.a
        g.narrate(f"Night. The broken ship ticks as it cools. {a.name} sits beside you and stares at one star for a long time.")
        g.say(M(subj=NP("we"), verb="leave", obj=NP("home"), tense="past"), gesture="sad",
              narration=f"{a.name} points at the star, then folds its hands over its heart, then points back over its shoulder.",
              teach=[("we", 1, "it drew a circle around itself and its ship"), ("home", 1, "it pointed at a star and held its heart"), ("PAST", 1, "it pointed back over its shoulder"),
                     ("leave", 1, "it turned its back and stepped away")])
        teach_obj = {"remember": NP("home"), "follow": NP("star"), "fear": NP("storm")}[self.verb]
        for subj in ("i", "we"):
            g.say(M(subj=NP(subj), verb=self.verb, obj=teach_obj), gesture="mime", narration=a.mime(self.verb),
                  teach=[(self.verb, 1, "it acted it out, twice")] + ([("we", 1, "it drew a circle around itself and its ship")] if subj == "we" else []))
        self._ask()

    def _ask(self, slow=False):
        self.g.say(self.q, gesture="ask", slow=slow,
                   narration=f"{self.a.name} turns to you. Its skin goes very still and very dark, as if it were holding its breath.",
                   teach=[("Q", 1, "it tilted its head as its voice rose")])

    def goals(self):
        return [{"text": "Answer its question with a full sentence in its language", "done": self.done}]

    def ui(self):
        return {"mode": "question"}

    def on_utterance(self, p, score):
        g, m = self.g, p.meaning
        if self.done or m.empty:
            return False
        self.tries += 1
        full = m.verb == self.verb and m.subj and m.subj.head == "i" and m.obj and m.obj.head in ("you", "we")
        if full:
            quality = (1.0 if p.canonical else 0.75) * (1.0 if m.tense == self.tense else 0.85)
            yes = m.neg == self.neg_is_yes
        elif m.intj in ("yes", "no"):
            quality, yes = 0.35, m.intj == "yes"
            if self.neg_is_yes:
                yes = not yes  # "no" to "do you fear us?" is the kind answer
        elif m.verb == self.verb:
            quality, yes = 0.5, m.neg == self.neg_is_yes
        else:
            quality, yes = 0.0, None
        if quality and (quality > self.best or self.tries >= 3 or full):
            self.best, self.stance, self.answer, self.answer_en = quality, yes, p.corrected, english(m)
        if quality >= 0.7 or self.tries >= 3:
            g.utterance_score(self.best, weight=3)
            if self.stance:
                self.a.feel(trust=10, joy=80, fear=-30)
                g.say(M(intj="thanks"), gesture="celebrate",
                      narration=f"{self.a.name} makes a sound you have never heard: low, rising, unbearably glad.")
            elif self.stance is False:
                self.a.feel(trust=-5, joy=-20)
                g.say(M(intj="yes"), gesture="sad", narration=f"{self.a.name} accepts your answer. Its glow dims, but it bows: you were honest.")
            self.done = True
            g.journal("mission", f"Mission complete — {self.title}.")
            g.finish()
            return True
        if quality:
            g.say(M(intj="yes"), gesture="tilt",
                  narration=f"{self.a.name} understands you — almost. It waits for the whole sentence, in its words.")
        else:
            self.a.feel(patience=-5)
        self._ask(slow=True)
        return True

    def nudge(self):
        if not self.done:
            self._ask(slow=True)
        return not self.done


MISSIONS = [FirstWords, Trade, Warning, Rescue, Question]
