"""Alien emotions and phrasebook discovery."""
from contact.alien import PERSONALITIES, Alien
from contact.language import NP, Language, Meaning
from contact.phrasebook import Phrasebook, guess_matches


def make(seed=1):
    lang = Language(seed)
    return lang, Alien(lang, seed), Phrasebook(lang)


def test_alien_is_deterministic_per_seed():
    a, b = Alien(Language(5), 5), Alien(Language(5), 5)
    assert (a.name, a.kind, a.hue, a.trust) == (b.name, b.kind, b.hue, b.trust)
    kinds = {Alien(Language(s), s).kind for s in range(40)}
    assert kinds == set(PERSONALITIES)


def test_emotions_clamp_and_understanding_builds_trust():
    _, a, _ = make()
    t0 = a.trust
    a.understood(1.0, ["water"])
    assert a.trust > t0 and "water" in a.proven
    a.feel(trust=1000, fear=-1000)
    assert a.trust == 100 and a.fear == 0


def test_gibberish_costs_patience_and_english_costs_more():
    _, a, _ = make()
    p = a.patience
    a.baffled(english_noise=False)
    mid = a.patience
    a.baffled(english_noise=True)
    assert p > mid > a.patience


def test_fear_drives_mood_and_joy_fades():
    _, a, _ = make()
    a.feel(fear=200)
    assert a.mood == "afraid"
    a.feel(fear=-200, joy=100)
    assert a.mood == "delighted"
    for _ in range(10):
        a.tick()
    assert a.joy < 20 and a.mood != "delighted"


def test_exhausted_alien_takes_mistakes_harder():
    _, a, _ = make()
    a.trust, a.patience = 50, 90
    a.feel(trust=-4)
    calm_loss = 50 - a.trust
    a.trust, a.patience = 50, 10
    a.feel(trust=-4)
    assert 50 - a.trust > calm_loss


def test_alien_speaks_only_its_language():
    lang, a, _ = make(8)
    line = a.say(Meaning(subj=NP("i"), verb="want", obj=NP("water")))
    assert line["text"] == lang.text(Meaning(subj=NP("i"), verb="want", obj=NP("water")))
    assert all(t["form"] in lang.surface for t in line["tokens"])


def test_phrasebook_heard_hunch_confirmed():
    lang, _, book = make()
    book.hear([{"word": "red", "form": lang.forms["red"], "role": "subj"}], 1)
    assert book.entries["red"]["status"] == "heard" and book.gloss_for("red") == (None, "heard")
    book.evidence("red", 1, "skin")
    assert book.entries["red"]["status"] == "hunch" and book.gloss_for("red") == ("red?", "hunch")
    book.evidence("red", 2, "skin again")
    assert book.confirmed("red")
    assert any(j["kind"] == "learned" and "'red'" in j["text"] for j in book.journal)


def test_phrasebook_only_contains_heard_words():
    _, _, book = make()
    assert book.public()["words"] == []
    assert all(not r["found"] and "text" not in r for r in book.public()["grammar"])


def test_guessing_confirms_or_corrects():
    lang, _, book = make()
    book.entry("drink", 1)
    assert not book.guess("drink", "eat", 2) and book.entries["drink"]["status"] == "guessed"
    assert book.gloss_for("drink") == ("eat?", "guessed")
    assert book.guess("drink", "to sip", 3) and book.confirmed("drink")
    assert guess_matches("stone", "stones") and guess_matches("FUT", "will") and not guess_matches("fire", "")


def test_plural_and_question_grammar_breakthroughs():
    lang, _, book = make(4)
    book.confirm("stone", 1, "test")
    book.hear([{"word": "stone", "form": lang.plurals["stone"], "role": "subj"}], 2)
    assert book.grammar["plural"]
    book.confirm("Q", 3, "test")
    assert book.grammar["question"]
    assert sum(j["kind"] == "grammar" for j in book.journal) == 2
