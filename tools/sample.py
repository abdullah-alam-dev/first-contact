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
from contact.language import Language, english  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seed", nargs="?", default="42")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    seed = int(a.seed) if a.seed.lstrip("-").isdigit() else a.seed
    lang, alien = Language(seed), None
    alien = Alien(lang, seed)
    print(f"Seed {seed}: the {lang.name} language, spoken by {alien.name}, {alien.title}")
    print(f"  consonants: {' '.join(lang.phon.consonants)}   vowels: {' '.join(lang.phon.vowels)}")
    for rule in lang.grammar.describe():
        print(f"  {rule['title']:<18} {rule['text']}")
    print("\n  Sample words: " + ", ".join(f"{lang.forms[w]} ({w})" for w in
                                         ["hello", "water", "fire", "stone", "want", "go", "child", "remember", "Q", "NEG"]))
    print()
    rng = random.Random(f"sample:{seed}")
    for i in range(a.n):
        m = lang.random_meaning(rng)
        text = lang.text(m)
        ok = "ok" if lang.parse(text).meaning == m else "MISMATCH"
        print(f"  {i + 1:>2}. {text:<44} {english(m):<52} [{ok}]")


if __name__ == "__main__":
    main()
