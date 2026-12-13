"""Print a generated language: its sounds, grammar, and sample sentences with meanings.

    python -m tools.sample 42 --n 20
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contact.alien import Alien  # noqa: E402
from contact.language import NP, Language, Meaning, english  # noqa: E402

M = Meaning
STORY = [M(intj="hello"), M(subj=NP("i"), verb="want", obj=NP("stone", count=3, qual="red")),
         M(subj=NP("you"), verb="touch", obj=NP("crystal", qual="blue"), neg=True),
         M(subj=NP("storm"), verb="come", tense="future"), M(subj=NP("storm"), verb="break", obj=NP("ship"), tense="past"),
         M(subj=NP("we"), verb="leave", obj=NP("home"), tense="past"), M(subj=NP("you"), verb="go", dir="left"),
         M(subj=NP("you"), verb="see", obj=NP("child"), q=True), M(subj=NP("you"), verb="remember", obj=NP("we"), tense="future", q=True),
         M(subj=NP("i"), verb="remember", obj=NP("you"), tense="future")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seed", nargs="?", default="42")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    seed = int(a.seed) if a.seed.lstrip("-").isdigit() else a.seed
    lang = Language(seed)
    alien = Alien(lang, seed)
    print(f"Seed {seed}: the {lang.name} language, spoken by {alien.name}, {alien.title}")
    print(f"  consonants: {' '.join(lang.phon.consonants)}   vowels: {' '.join(lang.phon.vowels)}")
    for rule in lang.grammar.describe():
        print(f"  {rule['title']:<18} {rule['text']}")
    print("\n  Sample words: " + ", ".join(f"{lang.forms[w]} ({w})" for w in
                                         ["hello", "water", "fire", "stone", "want", "go", "child", "remember", "Q", "NEG"]))
    print("\n  Sentences from the game:")
    for m in STORY:
        text = lang.text(m)
        print(f"    {text:<42} {english(m):<36} [{'ok' if lang.parse(text).meaning == m else 'MISMATCH'}]")
    print("\n  Random sentences (grammatical, not necessarily sensible):")
    rng = random.Random(f"sample:{seed}")
    for i in range(a.n):
        m = lang.random_meaning(rng)
        text = lang.text(m)
        ok = "ok" if lang.parse(text).meaning == m else "MISMATCH"
        print(f"  {i + 1:>2}. {text:<44} {english(m):<52} [{ok}]")


if __name__ == "__main__":
    main()
