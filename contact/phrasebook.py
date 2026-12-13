"""The player's phrasebook and discovery journal.

A word enters the phrasebook only once you have *heard* it. It becomes confirmed
when context makes it unmistakable (pointing, or the same gesture seen twice), or
when you guess its meaning and the alien nods. Nothing is revealed for free.
"""
from __future__ import annotations

import re

from .language import LEXICON, Language

CONFIRM_AT = 2  # evidence needed before a word's meaning is certain


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9?' -]", "", text.lower()).strip()


def guess_matches(word: str, guess: str) -> bool:
    g = _norm(guess)
    if g.startswith(("to ", "a ", "an ", "the ")):
        g = g.split(" ", 1)[1]
    spec = LEXICON[word]
    options = {_norm(spec.gloss).strip("()"), *(_norm(s) for s in spec.synonyms)}
    return bool(g) and (g in options or (g.endswith("s") and g[:-1] in options and spec.cat == "noun"))


class Phrasebook:
    def __init__(self, lang: Language):
        self.lang = lang
        self.entries: dict[str, dict] = {}
        self.journal: list[dict] = []
        self.grammar: dict[str, bool] = {g["id"]: False for g in lang.grammar.describe()}
        self.fresh: list[dict] = []  # journal entries produced by the current action

    # ------------------------------------------------------------------ core
    def _log(self, turn: int, kind: str, text: str, word: str | None = None):
        entry = {"turn": turn, "kind": kind, "text": text, "word": word}
        self.journal.append(entry)
        self.fresh.append(entry)

    def entry(self, word: str, turn: int) -> dict:
        if word not in self.entries:
            self.entries[word] = {"word": word, "form": self.lang.forms[word], "heard": 0, "evidence": 0,
                                  "status": "heard", "guess": None, "misses": 0, "since": turn}
            self._log(turn, "heard", f"You heard a new word: '{self.lang.forms[word]}'.", word)
        return self.entries[word]

    def confirmed(self, word: str) -> bool:
        return word in self.entries and self.entries[word]["status"] == "confirmed"

    @property
    def confirmed_words(self) -> list[str]:
        return [w for w, e in self.entries.items() if e["status"] == "confirmed"]

    def confirm(self, word: str, turn: int, how: str):
        e = self.entry(word, turn)
        if e["status"] == "confirmed":
            return
        e["status"], e["guess"] = "confirmed", LEXICON[word].gloss
        self._log(turn, "learned", f"You learned the word for '{LEXICON[word].gloss}': '{e['form']}' — {how}.", word)
        self._grammar_from_word(word, turn)

    def hear(self, tokens: list[dict], turn: int):
        """Every word the alien says goes into the phrasebook as heard."""
        for t in tokens:
            e = self.entry(t["word"], turn)
            e["heard"] += 1
            if t["form"] != self.lang.forms[t["word"]] and self.confirmed(t["word"]):
                self.discover_grammar("plural", turn, f"'{self.lang.forms[t['word']]}' became '{t['form']}' for more than one")
        roles = {t["role"]: t["word"] for t in tokens}
        if {"subj", "verb", "obj"} <= roles.keys() and all(self.confirmed(roles[r]) for r in ("subj", "verb", "obj")):
            self.discover_grammar("order", turn, "you understood a whole sentence: who, what, to whom")
        quals = [t["word"] for t in tokens if LEXICON[t["word"]].cat in ("qual", "num") and self.confirmed(t["word"])]
        if quals and any(LEXICON[t["word"]].cat == "noun" and self.confirmed(t["word"]) for t in tokens):
            self.discover_grammar("adjective", turn, "you heard a described thing and knew both words")

    def evidence(self, word: str, turn: int, how: str, strength: int = 1):
        e = self.entry(word, turn)
        if e["status"] == "confirmed":
            return
        e["evidence"] += strength
        if e["evidence"] >= CONFIRM_AT:
            self.confirm(word, turn, how)
        elif e["status"] == "heard":
            e["status"], e["guess"] = "hunch", LEXICON[word].gloss
            self._log(turn, "hunch", f"A hunch: '{e['form']}' might mean '{LEXICON[word].gloss}'. Hear it again to be sure.", word)

    def guess(self, word: str, text: str, turn: int) -> bool:
        e = self.entry(word, turn)
        if e["status"] == "confirmed":
            return guess_matches(word, text)
        if guess_matches(word, text):
            self.confirm(word, turn, "your guess was right")
            return True
        e["misses"] += 1
        e["guess"] = text.strip()[:24] or None
        e["status"] = "guessed"
        return False

    def discover_grammar(self, gid: str, turn: int, why: str):
        if self.grammar.get(gid) is False:
            self.grammar[gid] = True
            rule = next(g for g in self.lang.grammar.describe() if g["id"] == gid)
            self._log(turn, "grammar", f"Breakthrough — {rule['title']}: {rule['text']} ({why})")

    def _grammar_from_word(self, word: str, turn: int):
        if word == "Q":
            self.discover_grammar("question", turn, "it tilts its head every time it says it")
        elif word in ("NEG", "PAST", "FUT"):
            self.discover_grammar("verb", turn, "small words gather around the action")

    # ------------------------------------------------------------------ views
    def gloss_for(self, word: str) -> tuple[str | None, str]:
        e = self.entries.get(word)
        if not e:
            return None, "unknown"
        if e["status"] == "confirmed":
            return LEXICON[word].gloss, "confirmed"
        if e["status"] == "guessed" and e["guess"]:
            return e["guess"] + "?", "guessed"
        if e["status"] == "hunch":
            return LEXICON[word].gloss + "?", "hunch"
        return None, "heard"

    def public(self) -> dict:
        words = []
        for w, e in sorted(self.entries.items(), key=lambda kv: kv[1]["since"]):
            gloss, status = self.gloss_for(w)
            words.append({"form": e["form"], "gloss": gloss, "status": status, "heard": e["heard"],
                          "cat": LEXICON[w].cat if status == "confirmed" else None,
                          "plural": self.lang.plurals.get(w) if status == "confirmed" and self.grammar["plural"] else None})
        rules = [dict(g, found=self.grammar[g["id"]]) for g in self.lang.grammar.describe()]
        return {"words": words, "grammar": [r if r["found"] else {"id": r["id"], "title": r["title"], "found": False}
                                            for r in rules],
                "confirmed": len(self.confirmed_words), "heard": len(self.entries)}
