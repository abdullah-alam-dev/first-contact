"""Procedural language engine.

Every seed invents a complete language: a phonology (consonants, vowels, syllable
shapes), a ~120-word vocabulary built from it, and a grammar (word order, modifier
placement, plural morphology, question/negation/tense particles). Meanings are
structured objects; `realize` turns a meaning into an alien sentence and `parse`
turns an alien sentence back into a meaning. For every well-formed meaning,
parse(realize(m)) == m. The parser is also lenient: it recovers the intent of
learner sentences with wrong word order and reports the canonical correction.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

# id | category | english gloss | accepted synonyms | the alien's demonstrating gesture
_SPEC = """
i|pron|I|me,myself|presses a hand flat against its own chest
you|pron|you|yourself,u|points one long finger straight at you
we|pron|we|us,ourselves|draws a circle in the air around itself and its ship
they|pron|they|them,those|gestures toward the far horizon
it|pron|it|this,that,thing|points at the thing between you
what|pron|what|which,huh|turns its palms up, head tilted
hello|intj|hello|hi,greetings,hey|raises an open hand and waves it slowly
goodbye|intj|goodbye|bye,farewell|closes its raised hand, slowly
yes|intj|yes|yeah,correct,right,ok|nods its whole body, fronds bobbing
no|intj|no|nope,wrong,incorrect|shakes its head side to side
thanks|intj|thanks|thank you,thankyou,gratitude|bows low, fronds sweeping the ground
sorry|intj|sorry|apology,forgive me|lowers its eyes, fronds drooping
please|intj|please|beg|presses its palms together and leans in
careful|intj|careful|caution,beware,warning,watch out|throws out an arm to stop you
Q|part|(question)|question,?,ask,asking,query|tilts its head as its voice rises
NEG|part|not|no,don't,dont,negation,never,isn't|shakes its head while it speaks
PAST|part|(past)|did,before,ago,was,past tense,earlier,-ed|points back over its shoulder
FUT|part|(future)|will,later,soon,future tense,going to|points forward, toward the horizon
one|num|one|1,single|taps the ground once
two|num|two|2,pair|taps the ground twice
three|num|three|3|taps the ground three times
four|num|four|4|taps the ground four times
five|num|five|5|spreads all five fingers
left|dir|left|west|sweeps an arm to your left
right|dir|right|east|sweeps an arm to your right
up|dir|up|north,above,upward|points straight up
down|dir|down|south,below,downward|points at the ground
here|dir|here|this place|taps the ground at its feet
away|dir|away|far,there,off|flicks its hand outward, away from itself
inside|dir|inside|in,into,within|cups one hand over the other
outside|dir|outside|out,outdoors|opens both hands outward
red|qual|red|crimson,scarlet|its skin ripples a deep red
blue|qual|blue|azure|its skin ripples a cool blue
green|qual|green|emerald|its skin ripples green
gold|qual|gold|golden,yellow|its skin ripples gold
big|qual|big|large,huge,great|spreads its arms as wide as they go
small|qual|small|little,tiny|pinches two fingers almost together
hot|qual|hot|warm,burning|fans its face and pants
cold|qual|cold|freezing,chilly|hugs itself and shivers
good|qual|good|nice,fine,great|hums and strokes its own fronds
bad|qual|bad|evil,awful,wrong|recoils with a sour twist of its mouth
bright|qual|bright|shining,light,glowing|its skin flares bright as a lamp
dark|qual|dark|black,dim,shadow|its skin dims nearly to black
dangerous|qual|dangerous|danger,deadly,unsafe|crouches, eyes wide, and hisses
safe|qual|safe|secure,protected|exhales and lets its fronds settle
broken|qual|broken|cracked,damaged,shattered|snaps its hands apart like a breaking stick
heavy|qual|heavy|weighty|sags as if lifting something huge
eat|act|eat|eating,bite,consume|mimes biting and chewing
drink|act|drink|sip,drinking|cups its hands and sips from them
give|act|give|offer,hand,giving|holds out an open palm toward you
take|act|take|grab,get,taking|closes its hand and pulls it to its chest
see|act|see|look,watch,seeing|points at its own huge eyes
go|act|go|move,walk,going|walks two fingers across its palm
come|act|come|arrive,approach,coming|beckons with a curling finger
want|act|want|desire,wish,need|reaches out, fingers grasping at the air
help|act|help|aid,rescue,save|lifts an invisible weight together with you
fear|act|fear|afraid,scared,fright|cowers and covers its eyes
like|act|like|love,enjoy|hums warmly and pats its chest
know|act|know|understand,knowing|taps the side of its head
make|act|make|build,create|shapes something invisible with both hands
break|act|break|smash,breaking|snaps an invisible stick
open|act|open|opening|spreads cupped hands apart
hold|act|hold|keep,holding|cradles something in both hands
throw|act|throw|toss,hurl|winds back and flings its arm
run|act|run|flee,hurry,running|pumps its arms in place
stop|act|stop|halt,freeze|thrusts out a flat palm
find|act|find|search,discover|peers around, then pounces on something
follow|act|follow|chase,after|walks its fingers behind your hand
remember|act|remember|recall,memory,memories|closes its eyes and touches its forehead
stay|act|stay|remain,wait|plants both feet and goes very still
leave|act|leave|depart,abandon|turns its back and steps away
hurt|act|hurt|harm,pain,injure|jerks its hand back with a hiss of pain
sleep|act|sleep|rest,sleeping|rests its cheek on folded hands and closes its eyes
speak|act|speak|talk,say,speaking|opens and closes its hand by its mouth
hear|act|hear|listen,hearing|cups a hand behind its head-fronds
touch|act|touch|feel,touching|reaches out and lightly taps the air
burn|act|burn|burning,scorch|flutters its fingers upward like flames
stone|noun|stone|rock,pebble|lifts a stone and taps it
water|noun|water|pool,liquid|trails its fingers through the water
fire|noun|fire|flame,flames,campfire|holds its palms toward the fire
crystal|noun|crystal|gem,jewel|holds the crystal up to the light
fruit|noun|fruit|berry,food|lifts a round fruit
rope|noun|rope|cord,line|pulls the rope taut between its hands
tree|noun|tree|plant|lays a palm on the bark
star|noun|star|sun,planet|points up at one bright star
ship|noun|ship|spaceship,craft,vessel|lays a hand on the hull of its ship
flower|noun|flower|blossom,bloom|cups a flower without touching it
light|noun|light|lamp,glow|cups the lamp's glow in its hands
sky|noun|sky|heavens|sweeps both arms across the sky
storm|noun|storm|wind,tempest|whirls its arms, roaring
home|noun|home|house,homeworld|points at a star, then folds its hands over its heart
hand|noun|hand|palm,fingers|holds up its own hand
eye|noun|eye|eyes|touches the lid of one huge eye
child|noun|child|kid,baby,little one,young|holds a hand low, at the height of a small one
friend|noun|friend|ally,companion|links two fingers together
human|noun|human|person,man,woman,people|points at you, then draws your outline in the air
food|noun|food|meal|rubs its belly
seed|noun|seed|grain|rolls something tiny between two fingers
egg|noun|egg|eggs|cups an invisible oval with great care
door|noun|door|gate,hatch|traces a tall rectangle and swings it open
box|noun|box|crate,container|draws a square in the air
cave|noun|cave|tunnel,hole|forms a dark arch with its arms
river|noun|river|stream|snakes its hand forward, rippling
mountain|noun|mountain|hill,peak|draws a tall peak with both hands
sun|noun|sun|daylight|traces a big circle and squints
moon|noun|moon|crescent|traces a thin crescent overhead
night|noun|night|dark time,evening|covers its eyes and dims its skin
day|noun|day|morning,daytime|uncovers its eyes and brightens
bird|noun|bird|birds|flaps its long arms
fish|noun|fish|fishes|wriggles a flat hand
path|noun|path|road,way,trail|traces a winding line on the ground
sound|noun|sound|noise|cups its head-fronds and freezes
name|noun|name|names|touches its chest and hums its own name
heart|noun|heart|soul,feeling|presses both hands over its chest, pulsing
gift|noun|gift|present|offers you something with both hands, bowing
world|noun|world|planet,earth|shapes a great sphere with its arms
enemy|noun|enemy|foe,danger|bares its teeth at the shadows
medicine|noun|medicine|cure,healing,remedy|presses something to a wound and sighs
metal|noun|metal|iron,steel|raps its knuckles on the hull: clang
song|noun|song|music,singing|sways and hums three rising notes
"""

CATEGORIES = ("pron", "intj", "part", "num", "dir", "qual", "act", "noun")
PERSONAL = {"i", "you", "we", "they"}
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
NUM_WORD = {v: k for k, v in NUMBERS.items()}
TENSES = ("present", "past", "future")


@dataclass(frozen=True)
class WordSpec:
    id: str
    cat: str
    gloss: str
    synonyms: tuple[str, ...]
    mime: str


LEXICON: dict[str, WordSpec] = {}
for _line in _SPEC.strip().splitlines():
    _id, _cat, _gloss, _syn, _mime = _line.split("|")
    LEXICON[_id] = WordSpec(_id, _cat, _gloss, tuple(s for s in _syn.split(",") if s), _mime)
BY_CAT = {c: [w for w in LEXICON if LEXICON[w].cat == c] for c in CATEGORIES}

_IRREG_PLURAL = {"child": "children", "fish": "fish", "eye": "eyes", "human": "humans", "box": "boxes"}


def english_plural(word: str) -> str:
    if word in _IRREG_PLURAL:
        return _IRREG_PLURAL[word]
    if word.endswith("y") and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + ("es" if word.endswith(("s", "sh", "ch", "x")) else "s")


# ----------------------------------------------------------------------------- meaning


@dataclass(frozen=True)
class NP:
    """Noun phrase: a noun or pronoun with optional count and quality."""
    head: str
    plural: bool = False
    count: int | None = None
    qual: str | None = None

    def __post_init__(self):
        if LEXICON[self.head].cat == "pron":
            object.__setattr__(self, "plural", False)
            object.__setattr__(self, "count", None)
            object.__setattr__(self, "qual", None)
        elif self.count is not None:
            object.__setattr__(self, "plural", self.count > 1)


@dataclass(frozen=True)
class Meaning:
    intj: str | None = None
    subj: NP | None = None
    verb: str | None = None
    obj: NP | None = None
    dir: str | None = None
    tense: str = "present"
    neg: bool = False
    q: bool = False

    def __post_init__(self):
        if self.verb is None:  # tense, negation and direction live on the verb
            object.__setattr__(self, "tense", "present")
            object.__setattr__(self, "neg", False)
            object.__setattr__(self, "dir", None)

    @property
    def empty(self) -> bool:
        return self.intj is None and self.subj is None and self.verb is None and self.obj is None


@dataclass
class Token:
    form: str
    word: str
    gloss: str
    role: str

    def to_dict(self):
        return {"form": self.form, "word": self.word, "gloss": self.gloss, "role": self.role}


@dataclass
class Parse:
    meaning: Meaning
    canonical: bool
    unknown: list[str]
    corrected: str
    words: list[str] = field(default_factory=list)

    @property
    def understood(self) -> bool:
        return not self.meaning.empty


# ----------------------------------------------------------------------------- phonology

CONS_POOL = "p t k b d g m n s z v f r l h y w sh th kh q x ts zh".split()
CODA_POOL = {"n", "m", "s", "r", "l", "k", "t", "sh", "th", "x"}
VOWEL_POOL = "e i o u".split()
LONG_POOL = "aa ii oo ai ei au ou".split()


class Phonology:
    def __init__(self, rng: random.Random):
        self.consonants = rng.sample(CONS_POOL, rng.randint(7, 12))
        self.vowels = ["a"] + rng.sample(VOWEL_POOL, rng.randint(2, 4)) + rng.sample(LONG_POOL, rng.randint(0, 2))
        codas = [c for c in self.consonants if c in CODA_POOL]
        self.codas = rng.sample(codas, min(len(codas), rng.randint(1, 3))) or ["n"]
        self.shapes = {"CV": 6, "CVC": rng.choice([0, 1, 2, 3]), "V": rng.choice([0, 1]), "CVV": rng.choice([0, 1])}
        self.harshness = sum(c in {"k", "q", "x", "kh", "t", "g", "zh", "ts"} for c in self.consonants) / len(self.consonants)

    def syllable(self, rng: random.Random, initial: bool = True) -> str:
        shapes = [s for s, w in self.shapes.items() for _ in range(w) if initial or not s.startswith("V")]
        shape = rng.choice(shapes)
        out = ""
        for slot in shape:
            if slot == "C":
                out += rng.choice(self.codas if out else self.consonants)
            else:
                after_vowel = out.endswith(tuple("aeiou"))
                out += rng.choice(self.vowels if not after_vowel else [v for v in self.vowels if len(v) == 1 and v != out[-1]])
        return out

    def word(self, rng: random.Random, nsyl: int) -> list[str]:
        return [self.syllable(rng, i == 0) for i in range(nsyl)]


# ----------------------------------------------------------------------------- grammar

_TRIPLE = re.compile(r"(.)\1\1")
ORDERS = ("SVO", "SOV", "VSO", "VOS", "OVS", "OSV")


@dataclass
class Grammar:
    order: str
    adj_after: bool
    num_after: bool
    q_initial: bool
    plural: str          # suffix | prefix | redup
    affix: str
    vc_order: tuple      # arrangement of N(eg) T(ense) V(erb) D(irection) in the verb complex

    def describe(self) -> list[dict]:
        s, v, o = ("subject", "action", "object")
        seq = " → ".join({"S": s, "V": v, "O": o}[c] for c in self.order)
        plural = {"suffix": f"add '-{self.affix}' to the end of a word",
                  "prefix": f"add '{self.affix}-' to the front of a word",
                  "redup": "repeat the first syllable of the word"}[self.plural]
        return [
            {"id": "order", "title": "Word order", "text": f"Sentences run {seq}  ({self.order})."},
            {"id": "plural", "title": "Plural", "text": f"For more than one, {plural}."},
            {"id": "adjective", "title": "Describing words",
             "text": "Qualities come " + ("after" if self.adj_after else "before") + " the thing they describe; numbers come "
             + ("after." if self.num_after else "before.")},
            {"id": "question", "title": "Questions",
             "text": "A question particle goes at the " + ("start" if self.q_initial else "end") + " of the sentence."},
            {"id": "verb", "title": "Around the action",
             "text": "Negation, tense and direction cluster around the action in the order: "
             + " ".join({"N": "[not]", "T": "[tense]", "V": "ACTION", "D": "[direction]"}[c] for c in self.vc_order) + "."},
        ]


class Language:
    """A complete invented language, deterministic for a given seed."""

    def __init__(self, seed: int | str):
        self.seed = seed
        rng = random.Random(f"lang:{seed}")
        self.phon = Phonology(rng)
        vc = ["N", "T", "D"]
        rng.shuffle(vc)
        vc.insert(rng.randint(0, 3), "V")
        self.grammar = Grammar(
            order=rng.choice(ORDERS), adj_after=rng.random() < 0.5, num_after=rng.random() < 0.35,
            q_initial=rng.random() < 0.5, plural=rng.choice(["suffix", "suffix", "prefix", "redup"]),
            affix=rng.choice(self.phon.consonants) + rng.choice([v for v in self.phon.vowels if len(v) == 1]),
            vc_order=tuple(vc))
        self.forms: dict[str, str] = {}       # word id -> surface form
        self.syllables: dict[str, list[str]] = {}
        self.plurals: dict[str, str] = {}     # noun id -> plural form
        used: set[str] = {self.grammar.affix}
        lengths = {"part": [1], "pron": [1], "intj": [1, 1, 2], "num": [1, 2], "dir": [1, 2],
                   "qual": [1, 2, 2], "act": [1, 2, 2], "noun": [1, 2, 2, 2, 3]}
        for wid, spec in LEXICON.items():
            for attempt in range(500):
                n = rng.choice(lengths[spec.cat]) + (attempt // 150)
                syl = self.phon.word(rng, n)
                form = "".join(syl)
                plural = self._pluralize(syl) if spec.cat == "noun" else None
                bad = _TRIPLE.search(form + " " + (plural or ""))
                if bad or len(form) < 2 or form in used or (plural and (plural in used or plural == form)):
                    continue
                break
            else:  # pragma: no cover - the inventory is far larger than the lexicon
                raise RuntimeError("phonology exhausted")
            self.forms[wid], self.syllables[wid] = form, syl
            used.add(form)
            if plural:
                self.plurals[wid] = plural
                used.add(plural)
        self.surface: dict[str, tuple[str, bool]] = {f: (w, False) for w, f in self.forms.items()}
        self.surface.update({f: (w, True) for w, f in self.plurals.items()})
        self.name = self.proper_name(rng, 3).capitalize()

    def _pluralize(self, syl: list[str]) -> str:
        g, stem = self.grammar, "".join(syl)
        return {"suffix": stem + g.affix, "prefix": g.affix + stem, "redup": syl[0] + stem}[g.plural]

    def proper_name(self, rng: random.Random, nsyl: int) -> str:
        while True:
            name = "".join(self.phon.word(rng, nsyl))
            if name not in self.surface and len(name) >= 4:
                return name

    # ------------------------------------------------------------------ realize

    def form_of(self, word: str, plural: bool = False) -> str:
        return self.plurals[word] if plural and word in self.plurals else self.forms[word]

    def _np_tokens(self, np: NP, role: str) -> list[Token]:
        spec = LEXICON[np.head]
        gloss = english_plural(spec.gloss) if np.plural else spec.gloss
        head = [Token(self.form_of(np.head, np.plural), np.head, gloss, role)]
        g = self.grammar
        num = [Token(self.forms[NUM_WORD[np.count]], NUM_WORD[np.count], NUM_WORD[np.count], role)] if np.count else []
        adj = [Token(self.forms[np.qual], np.qual, LEXICON[np.qual].gloss, role)] if np.qual else []
        before = ([] if g.num_after else num) + ([] if g.adj_after else adj)
        after = (adj if g.adj_after else []) + (num if g.num_after else [])
        return before + head + after

    def realize(self, m: Meaning) -> list[Token]:
        g = self.grammar
        parts: dict[str, list[Token]] = {"S": [], "O": [], "V": []}
        if m.subj:
            parts["S"] = self._np_tokens(m.subj, "subj")
        if m.obj:
            parts["O"] = self._np_tokens(m.obj, "obj")
        if m.verb:
            slots = {"V": [Token(self.forms[m.verb], m.verb, LEXICON[m.verb].gloss, "verb")], "N": [], "T": [], "D": []}
            if m.neg:
                slots["N"] = [Token(self.forms["NEG"], "NEG", "not", "neg")]
            if m.tense != "present":
                pid = "PAST" if m.tense == "past" else "FUT"
                slots["T"] = [Token(self.forms[pid], pid, LEXICON[pid].gloss, "tense")]
            if m.dir:
                slots["D"] = [Token(self.forms[m.dir], m.dir, LEXICON[m.dir].gloss, "dir")]
            parts["V"] = [t for k in g.vc_order for t in slots[k]]
            body = [t for k in g.order for t in parts[k]]
        else:
            body = parts["S"] + parts["O"]
        out = [Token(self.forms[m.intj], m.intj, LEXICON[m.intj].gloss, "intj")] if m.intj else []
        q = [Token(self.forms["Q"], "Q", "(question)", "q")] if m.q else []
        return out + (q + body if g.q_initial else body + q)

    def text(self, m: Meaning) -> str:
        return " ".join(t.form for t in self.realize(m))

    def slow(self, m: Meaning) -> str:
        """The same sentence spoken slowly: syllables separated."""
        out = []
        for t in self.realize(m):
            syl = list(self.syllables[t.word])
            if t.form != self.forms[t.word]:  # plural form: show the affix as its own beat
                a = self.grammar.affix if self.grammar.plural != "redup" else syl[0]
                syl = syl + [a] if self.grammar.plural == "suffix" else [a] + syl
            out.append("·".join(syl))
        return "  ".join(out)

    # ------------------------------------------------------------------ parse

    @staticmethod
    def tokenize(text: str) -> list[str]:
        return [t for t in re.split(r"[^a-z']+", text.lower().replace("·", "")) if t]

    def parse(self, text: str) -> Parse:
        raw = self.tokenize(text)
        g = self.grammar
        items, unknown = [], []
        for tok in raw:
            if tok in self.surface:
                w, pl = self.surface[tok]
                items.append((w, pl))
            else:
                unknown.append(tok)
        cats = [LEXICON[w].cat for w, _ in items]
        intj = next((w for (w, _), c in zip(items, cats) if c == "intj"), None)
        verb = next((w for (w, _), c in zip(items, cats) if c == "act"), None)
        direction = next((w for (w, _), c in zip(items, cats) if c == "dir"), None)
        q = any(w == "Q" for w, _ in items)
        neg = any(w == "NEG" for w, _ in items)
        tense = "present"
        for w, _ in items:
            tense = {"PAST": "past", "FUT": "future"}.get(w, tense)

        # chunk noun phrases: modifiers attach before or after their head per the grammar
        nps: list[dict] = []
        pending: list[str] = []
        last = None
        for (w, pl), c in zip(items, cats):
            if c in ("noun", "pron"):
                last = {"head": w, "plural": pl, "count": None, "qual": None}
                for mod in pending:
                    self._attach(last, mod)
                pending = []
                nps.append(last)
            elif c in ("num", "qual"):
                after = g.num_after if c == "num" else g.adj_after
                slot = "count" if c == "num" else "qual"
                if after and last is not None and last[slot] is None:
                    self._attach(last, w)
                else:
                    pending.append(w)
            else:
                last = None
        if pending and nps:
            for mod in pending:
                self._attach(nps[-1], mod)

        def mk(d):
            if LEXICON[d["head"]].cat == "pron":
                return NP(d["head"])
            return NP(d["head"], plural=d["plural"] or (d["count"] or 0) > 1, count=d["count"], qual=d["qual"])

        phrases = [mk(d) for d in nps[:2]]
        subj = obj = None
        if len(phrases) == 2:
            subj, obj = phrases
            if verb and g.order.index("O") < g.order.index("S"):
                subj, obj = obj, subj
        elif len(phrases) == 1:
            subj = phrases[0]
        m = Meaning(intj=intj, subj=subj, verb=verb, obj=obj, dir=direction, tense=tense, neg=neg, q=q)
        # every action needs an explicit subject: "go left" alone is understood, but corrected
        canonical = not unknown and len(nps) <= 2 and not (verb and subj is None) and self.text(m).split() == raw
        if not canonical and verb:
            m = self._repair(m)
        words = [w for w, _ in items]
        return Parse(m, canonical, unknown, self.text(m) if not m.empty else "", words)

    @staticmethod
    def _attach(np: dict, mod: str):
        if mod in NUMBERS:
            np["count"] = np["count"] or NUMBERS[mod]
        else:
            np["qual"] = np["qual"] or mod

    def _repair(self, m: Meaning) -> Meaning:
        """Learner-sentence heuristics: personal pronouns are subjects; commands default to 'you'."""
        subj, obj = m.subj, m.obj
        is_pers = lambda np: np is not None and np.head in PERSONAL
        if subj and obj and is_pers(obj) and not is_pers(subj):
            subj, obj = obj, subj
        elif subj and not obj and not is_pers(subj) and subj.head != "it":
            subj, obj = None, subj
        if subj is None:
            subj = NP("you") if (m.dir or m.verb in {"go", "come", "run", "stop", "follow", "stay"}) else NP("i")
        return Meaning(m.intj, subj, m.verb, obj, m.dir, m.tense, m.neg, m.q)

    # ------------------------------------------------------------------ utilities

    def lexicon(self) -> list[dict]:
        return [{"word": w, "form": f, "cat": LEXICON[w].cat, "gloss": LEXICON[w].gloss} for w, f in self.forms.items()]

    def random_meaning(self, rng: random.Random) -> Meaning:
        def np(allow_pron=True):
            if allow_pron and rng.random() < 0.35:
                return NP(rng.choice(BY_CAT["pron"]))
            count = rng.choice([None, None, 1, 2, 3, 4, 5])
            return NP(rng.choice(BY_CAT["noun"]), plural=count is None and rng.random() < 0.3, count=count,
                      qual=rng.choice([None] + BY_CAT["qual"]))
        if rng.random() < 0.15:
            return Meaning(intj=rng.choice(BY_CAT["intj"]), subj=np() if rng.random() < 0.4 else None)
        verb = rng.choice(BY_CAT["act"]) if rng.random() < 0.85 else None
        return Meaning(
            intj=rng.choice(BY_CAT["intj"]) if rng.random() < 0.15 else None, subj=np(),
            verb=verb, obj=np() if rng.random() < 0.7 else None,
            dir=rng.choice(BY_CAT["dir"]) if rng.random() < 0.25 else None,
            tense=rng.choice(TENSES), neg=rng.random() < 0.3, q=rng.random() < 0.3)


# ----------------------------------------------------------------------------- english

_PRON_EN = {"i": ("I", "me"), "you": ("you", "you"), "we": ("we", "us"), "they": ("they", "them"),
            "it": ("it", "it"), "what": ("what", "what")}
_PAST = {"eat": "ate", "drink": "drank", "give": "gave", "take": "took", "see": "saw", "go": "went",
         "come": "came", "know": "knew", "make": "made", "break": "broke", "hold": "held", "throw": "threw",
         "run": "ran", "find": "found", "leave": "left", "hurt": "hurt", "sleep": "slept", "speak": "spoke",
         "hear": "heard", "stop": "stopped", "carry": "carried"}
_INTJ_EN = {"thanks": "Thank you", "careful": "Careful", "goodbye": "Goodbye"}


def np_english(np: NP, obj: bool = False) -> str:
    if np.head in _PRON_EN:
        return _PRON_EN[np.head][obj]
    noun = LEXICON[np.head].gloss
    noun = english_plural(noun) if np.plural else noun
    det = NUM_WORD[np.count] if np.count else (None if np.head == "home" and not np.qual else "the")
    return " ".join(x for x in (det, LEXICON[np.qual].gloss if np.qual else None, noun) if x)


def english(m: Meaning) -> str:
    """Render a meaning as a natural English sentence."""
    lead = (_INTJ_EN.get(m.intj, m.intj.capitalize()) + ("!" if m.subj or m.verb else ".")) if m.intj else ""
    if not m.subj and not m.verb:
        return lead
    subj = np_english(m.subj) if m.subj else "you"
    third = m.subj is not None and m.subj.head not in {"i", "you", "we", "they"} and not m.subj.plural
    if not m.verb:
        if not m.obj:
            body = subj[0].upper() + subj[1:]
            return (lead + " " + body + ("?" if m.q else ".")).strip()
        be = "is" if third else ("am" if m.subj.head == "i" else "are")
        o = np_english(m.obj, obj=False)
        if m.obj.head == "what":
            body = f"What {be} {subj}?"
        elif m.q:
            body = f"{be.capitalize()} {subj} {o}?"
        else:
            body = f"{subj[0].upper() + subj[1:]} {be} {o}."
        return (lead + " " + body).strip()
    base = LEXICON[m.verb].gloss
    past = _PAST.get(base, base + ("d" if base.endswith("e") else "ed"))
    tail = " ".join(x for x in (np_english(m.obj, obj=True) if m.obj and m.obj.head != "what" else None,
                                LEXICON[m.dir].gloss if m.dir else None) if x)
    wh = m.obj is not None and m.obj.head == "what"
    if m.q or wh:
        aux = {"present": "does" if third else "do", "past": "did", "future": "will"}[m.tense]
        aux += "n't" if m.neg else ""
        aux = "won't" if m.tense == "future" and m.neg else aux
        body = f"{aux} {subj} {base} {tail}".strip()
        body = ("What " + body if wh else body[0].upper() + body[1:]) + "?"
    else:
        if m.neg:
            aux = {"present": "doesn't" if third else "don't", "past": "didn't", "future": "won't"}[m.tense]
            verb = f"{aux} {base}"
        else:
            verb = {"present": base + ("es" if base.endswith(("sh", "ch", "o", "s")) else "s") if third else base,
                    "past": past, "future": "will " + base}[m.tense]
            if third and m.tense == "present" and base.endswith("y") and base[-2] not in "aeiou":
                verb = base[:-1] + "ies"
        body = f"{subj} {verb} {tail}".strip()
        body = body[0].upper() + body[1:] + "."
    return (lead + " " + body).strip()
