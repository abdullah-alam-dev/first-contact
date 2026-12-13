import random
import re

import pytest

from contact.language import BY_CAT, LEXICON, NP, Language, Meaning, english

SEEDS = [0, 1, 7, 42, 99, 1234, 2026, "nebula", "first contact", 31337]


@pytest.mark.parametrize("seed", SEEDS)
def test_round_trip_hundreds_of_sentences(seed):
    lang, rng = Language(seed), random.Random(f"rt:{seed}")
    for _ in range(500):
        m = lang.random_meaning(rng)
        p = lang.parse(lang.text(m))
        assert p.meaning == m, (lang.text(m), m, p.meaning)
        assert p.canonical and not p.unknown


def test_same_seed_same_language():
    a, b = Language(42), Language(42)
    assert a.forms == b.forms and a.plurals == b.plurals and a.grammar == b.grammar and a.name == b.name


def test_different_seeds_different_languages():
    langs = [Language(s) for s in range(30)]
    for i, a in enumerate(langs):
        for b in langs[i + 1:]:
            assert a.forms != b.forms
            shared = sum(a.forms[w] == b.forms[w] for w in a.forms)
            assert shared < 25  # a few short words may coincide, never the language
    assert len({(l.grammar.order, l.grammar.plural, l.grammar.q_initial, l.grammar.adj_after) for l in langs}) > 10


def test_vocabulary_size_and_categories():
    assert 115 <= len(LEXICON) <= 130
    for cat, n in {"noun": 40, "act": 25, "qual": 14, "num": 5, "pron": 6, "part": 4}.items():
        assert len(BY_CAT[cat]) >= n


def test_surface_forms_unique_and_well_formed():
  for seed in range(40):
    lang = Language(seed)
    forms = list(lang.forms.values()) + list(lang.plurals.values())
    assert len(forms) == len(set(forms))
    assert all(re.fullmatch(r"[a-z]{2,}", f) for f in forms)
    assert not any(re.search(r"(.)\1\1", f) for f in forms)


def _roles(lang, m):
    return [t.role for t in lang.realize(m)]


def test_word_order_rule_holds():
  for seed in range(30):
    lang = Language(seed)
    m = Meaning(subj=NP("fire"), verb="hurt", obj=NP("hand"))
    roles = [r for r in _roles(lang, m) if r in ("subj", "verb", "obj")]
    order = "".join({"subj": "S", "verb": "V", "obj": "O"}[r] for r in roles)
    assert order == lang.grammar.order


def test_question_negation_tense_and_plural_markers():
  for seed in range(20):
    lang = Language(seed)
    g = lang.grammar
    q = lang.realize(Meaning(subj=NP("you"), verb="see", obj=NP("star"), q=True))
    assert (q[0].word if g.q_initial else q[-1].word) == "Q"
    neg = lang.realize(Meaning(subj=NP("we"), verb="eat", obj=NP("fruit"), neg=True, tense="past"))
    words = [t.word for t in neg]
    assert "NEG" in words and "PAST" in words
    assert "NEG" not in [t.word for t in lang.realize(Meaning(subj=NP("we"), verb="eat"))]
    plural = lang.realize(Meaning(subj=NP("stone", count=3)))
    stone = next(t for t in plural if t.word == "stone")
    assert stone.form == lang.plurals["stone"] != lang.forms["stone"]


def test_modifier_placement():
  for seed in range(20):
    lang = Language(seed)
    toks = [t.word for t in lang.realize(Meaning(subj=NP("crystal", count=2, qual="red")))]
    assert (toks.index("red") > toks.index("crystal")) == lang.grammar.adj_after
    assert (toks.index("two") > toks.index("crystal")) == lang.grammar.num_after


def test_lenient_parse_corrects_word_order():
    lang = Language(5)
    m = Meaning(subj=NP("i"), verb="want", obj=NP("water"))
    scrambled = " ".join(reversed(lang.text(m).split()))
    p = lang.parse(scrambled)
    if scrambled != lang.text(m):
        assert not p.canonical
    assert p.meaning == m and p.corrected == lang.text(m)


def test_missing_subject_is_repaired():
    # only unambiguous when the subject precedes the verb (in VSO, "want crystal" really means "the crystal wants")
    lang = next(l for l in map(Language, range(100)) if l.grammar.order.index("S") < l.grammar.order.index("V"))
    p = lang.parse(f"{lang.forms['want']} {lang.forms['crystal']}")
    assert p.meaning.subj == NP("i") and p.meaning.verb == "want" and p.meaning.obj == NP("crystal")
    p = lang.parse(f"{lang.forms['go']} {lang.forms['left']}")
    assert p.meaning.subj == NP("you") and p.meaning.dir == "left"


def test_unknown_words_reported_and_english_noise_not_understood():
    lang = Language(3)
    p = lang.parse("hello there friend")
    assert not p.understood and p.unknown == ["hello", "there", "friend"] or set(p.unknown) <= {"hello", "there", "friend"}
    p = lang.parse(f"{lang.forms['water']} zzzqqq")
    assert p.understood and "zzzqqq" in p.unknown and not p.canonical


def test_english_rendering():
    assert english(Meaning(subj=NP("you"), verb="remember", obj=NP("we"), tense="future", q=True)) == "Will you remember us?"
    assert english(Meaning(subj=NP("you"), verb="touch", obj=NP("crystal", qual="red"), neg=True)) == "You don't touch the red crystal."
    assert english(Meaning(subj=NP("i"), verb="want", obj=NP("stone", count=3, qual="blue"))) == "I want three blue stones."
    assert english(Meaning(subj=NP("storm"), verb="break", obj=NP("ship"), tense="past")) == "The storm broke the ship."
    assert english(Meaning(subj=NP("it"), obj=NP("what"), q=True)) == "What is it?"
    assert english(Meaning(intj="hello")) == "Hello."
    assert english(Meaning(subj=NP("we"), verb="leave", obj=NP("home"), tense="past")) == "We left home."
    assert english(Meaning(subj=NP("enemy", count=2))) == "Two enemies."


def test_slow_speech_separates_syllables():
    lang = Language(11)
    m = Meaning(subj=NP("stone", count=2))
    assert lang.slow(m).replace("·", "").replace("  ", " ") == lang.text(m)
