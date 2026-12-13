"""Missions, scoring, endings, learnability and saves."""
import pytest

from contact.game import Game
from contact.language import NP, Meaning
from tools.autoplay import Learner


def say(g, m):
    return g.act("say", text=g.lang.text(m))


def test_opening_is_a_greeting_in_its_language():
    g = Game(42)
    first = next(l for l in g.log if l["speaker"] == "alien")
    assert first["text"] == g.lang.forms["hello"] and first["gesture"] == "wave"
    assert g.book.entries["hello"]["status"] == "hunch"


def test_pointing_names_objects_and_escalates():
    g = Game(3)
    stone = next(o for o in g.scene if o["id"] == "stone")
    r1 = g.act("point", obj="stone")
    assert r1["lines"][0]["text"] == g.lang.forms["stone"] and g.book.confirmed("stone")
    r2 = g.act("point", obj="stone")
    assert g.lang.forms[stone["qual"]] in r2["lines"][0]["text"]
    r3 = g.act("point", obj="stone")
    assert g.lang.plurals["stone"] in r3["lines"][0]["text"]


@pytest.mark.parametrize("seed", [1, 42, 777, "zeta"])
def test_first_ten_words_within_three_minutes(seed):
    """A first-time player who just points at things learns 10 words in well under 3 minutes."""
    g = Game(seed)
    g.act("say", text=g.lang.forms["hello"])
    actions = 1
    for o in g.scene:
        if len(g.book.confirmed_words) >= 10:
            break
        g.act("point", obj=o["id"])
        actions += 1
    assert len(g.book.confirmed_words) >= 10
    assert actions * 12 <= 180  # even at a slow 12 seconds per action


def test_first_words_mission_flow():
    g = Game(11)
    m = g.mission
    say(g, Meaning(intj="hello"))
    assert m.greeted and g.book.confirmed("hello")
    for o in g.scene[:4]:
        g.act("point", obj=o["id"])
    assert m.target is not None and g.state()["mission"]["ui"]["mode"] == "quiz"
    say(g, Meaning(subj=NP("water" if m.target["noun"] != "water" else "fire")))  # wrong answer
    assert m.right == 0
    while not m.done:
        g.act("say", text=g.lang.forms[m.target["noun"]])
    assert g.mi == 1 and g.mission.title == "The Trade"


def advance_to(seed, mission_index):
    learner = Learner(seed)
    while learner.g.mi < mission_index:
        assert learner.g.turn < 200, "learner stuck"
        getattr(learner, "m_" + learner.g.mission.key)(learner.state["mission"]["ui"])
    return learner.g


def test_trade_requires_exact_items():
    g = advance_to(5, 1)
    t = g.mission
    req = t.requests[0]
    wrong = next(x for x in t.inventory if x["noun"] != req.head)
    trust = g.alien.trust
    g.act("offer", items=[{"key": wrong["key"], "count": 1}])
    assert t.i == 0 and g.comprehension[-1] is False and g.alien.trust < trust
    right = next(x for x in t.inventory if x["noun"] == req.head)
    g.act("offer", items=[{"key": right["key"], "count": 1}])
    assert t.i == 1
    req = t.requests[1]
    item = next(x for x in t.inventory if x["noun"] == req.head)
    g.act("offer", items=[{"key": item["key"], "count": req.count - 1}])  # one too few
    assert t.i == 1


def test_warning_wrong_choice_frightens_and_right_choice_advances():
    g = advance_to(8, 2)
    w = g.mission
    choices, right = w.rounds[0]
    right_idx = w.order[0].index(choices.index(right))
    fear = g.alien.fear
    g.act("choose", index=(right_idx + 1) % 4)
    assert g.alien.fear > fear and w.i == 0
    g.act("choose", index=right_idx)
    assert w.i == 1


def test_rescue_follow_and_guide():
    g = advance_to(13, 3)
    r = g.mission
    wrong = next(d for d in ("up", "down", "left", "right") if d != r._next_dir())
    g.act("move", dir=wrong)
    assert r.step == 0
    while r.phase == "follow":
        g.act("move", dir=r._next_dir())
    assert r.it == r.ledge
    from contact.missions import DIRS, _bfs
    while not r.done:
        dist = _bfs(r.walls, r.child)
        d = next(d for d, (dy, dx) in DIRS.items() if dist.get((r.it[0] + dy, r.it[1] + dx), 99) < dist[r.it])
        say(g, Meaning(subj=NP("you"), verb="go", dir=d))
    assert g.mi == 4


def test_rescue_walls_block_movement():
    g = advance_to(13, 3)
    r = g.mission
    while r.phase == "follow":
        g.act("move", dir=r._next_dir())
    from contact.missions import DIRS
    blocked = [d for d, (dy, dx) in DIRS.items() if not (0 <= r.it[0] + dy < 5 and 0 <= r.it[1] + dx < 5)
               or (r.it[0] + dy, r.it[1] + dx) in r.walls]
    if blocked:
        before = r.it
        say(g, Meaning(subj=NP("you"), verb="go", dir=blocked[0]))
        assert r.it == before


@pytest.mark.parametrize("answer,quality", [("full", 1.0), ("yes", 0.35)])
def test_question_grading_and_ending(answer, quality):
    g = advance_to(21, 4)
    q = g.mission
    if answer == "full":
        say(g, Meaning(subj=NP("i"), verb=q.verb, obj=NP("you"), tense=q.tense, neg=q.neg_is_yes))
    else:
        for _ in range(3):
            say(g, Meaning(intj="yes"))
    assert q.done and q.best == quality and g.ending is not None
    assert g.ending["key"] in ("kin", "envoy", "gesture", "static")


@pytest.mark.parametrize("fl,tr,stance,key", [(80, 80, True, "kin"), (80, 80, False, "envoy"), (80, 30, True, "envoy"),
                                               (30, 80, True, "gesture"), (30, 30, True, "static")])
def test_endings_depend_on_fluency_and_trust(monkeypatch, fl, tr, stance, key):
    g = Game(2)
    monkeypatch.setattr(g, "fluency", lambda: fl)
    g.alien.trust = tr
    g.missions[-1].stance = stance
    g.finish()
    assert g.ending["key"] == key and g.ending["grade"] == Game.grade(fl)


def test_fluency_score_and_grades():
    g = Game(4)
    assert 0 <= g.fluency() <= 20
    assert [Game.grade(x) for x in (95, 85, 70, 55, 10)] == ["S", "A", "B", "C", "D"]
    g.scores, g.comprehension = [1.0] * 10, [True] * 10
    assert g.fluency() >= 60


@pytest.mark.parametrize("seed", [42, 2026, 7, "orion"])
def test_auto_player_completes_all_missions(seed):
    result = Learner(seed).play()
    assert all(result["missions"]) and result["ending"] is not None
    assert result["first_10_words_turn"] <= 15
    assert result["ending"]["fluency"] >= 60


def test_careless_player_scores_lower_than_careful():
    careful = Learner(42).play()["ending"]
    careless = Learner(42, skill=0.35).play()["ending"]
    assert careful["fluency"] > careless["fluency"] and careful["trust"] > careless["trust"]


def test_same_seed_same_game_and_save_replay():
    a = Learner(99)
    a.play()
    b = Game.load(a.g.save())
    assert b.state() == a.g.state()
    assert Game(99).state()["log"] == Game(99).state()["log"]
    assert Game(99).lang.name != Game(100).lang.name


def test_gibberish_and_english_are_not_understood():
    g = Game(6)
    p = g.alien.patience
    r = g.act("say", text="hello what is your name")
    assert g.scores[-1] == 0.0 and g.alien.patience < p
    assert r["lines"][-1]["tokens"][-1]["form"] in g.lang.surface


def test_guess_and_repeat_actions():
    g = Game(12)
    g.act("point", obj="water")
    g.act("point", obj="water")  # quality word now a hunch
    q = next(o["qual"] for o in g.scene if o["id"] == "water")
    g.act("guess", form=g.lang.forms[q], meaning="banana")
    assert not g.book.confirmed(q) or g.book.entries[q]["evidence"] >= 2
    g.act("guess", form=g.lang.forms[q], meaning=q)
    assert g.book.confirmed(q)
    r = g.act("repeat")
    assert r["lines"][0]["slow"] is True
