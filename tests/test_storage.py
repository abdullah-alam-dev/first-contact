"""Server-mode storage is bounded: LRU in memory, TTL + cap on disk, and active games are never evicted."""
from contact.api import Api
from contact.storage import DAY, SaveStore


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def make_api(tmp_path, clock, **kw):
    store = SaveStore(tmp_path, prune_every=10**9, clock=clock)
    ids = iter(f"{i:012x}" for i in range(1, 10**6))
    return Api(load=store.load, store=store.store, new_id=lambda: next(ids), clock=clock, **kw), store


def test_memory_is_lru_bounded_and_eviction_is_lossless(tmp_path):
    clock = Clock()
    api, _ = make_api(tmp_path, clock, max_games=3, active=60)
    first = api.handle("POST", "/api/new", {"seed": 1})["game_id"]
    api.handle("POST", f"/api/game/{first}/point", {"obj": "fire"})
    before = api.handle("GET", f"/api/game/{first}")["state"]
    clock.advance(120)  # the first game goes quiet
    others = [api.handle("POST", "/api/new", {"seed": s})["game_id"] for s in (2, 3, 4)]
    assert len(api.games) == 3 and first not in api.games  # least recently used, and idle: evicted
    assert list(api.games) == others
    after = api.handle("GET", f"/api/game/{first}")["state"]  # rebuilt from its save on demand
    assert after == before


def test_recently_used_games_move_to_the_back_of_the_queue(tmp_path):
    clock = Clock()
    api, _ = make_api(tmp_path, clock, max_games=2, active=60)
    a = api.handle("POST", "/api/new", {"seed": 1})["game_id"]
    b = api.handle("POST", "/api/new", {"seed": 2})["game_id"]
    clock.advance(120)
    api.handle("POST", f"/api/game/{a}/idle", {})  # a is used again: b is now the oldest
    clock.advance(1)
    api.handle("POST", "/api/new", {"seed": 3})
    assert a in api.games and b not in api.games


def test_active_games_are_never_evicted_mid_play(tmp_path):
    clock = Clock()
    api, _ = make_api(tmp_path, clock, max_games=2, active=1800)
    players = [api.handle("POST", "/api/new", {"seed": s})["game_id"] for s in range(5)]
    for _ in range(4):  # everyone keeps playing, a minute apart: all stay active
        clock.advance(60)
        for gid in players:
            api.handle("POST", f"/api/game/{gid}/idle", {})
    assert set(players) <= set(api.games)  # over the soft cap rather than evicting an active game
    clock.advance(1801)  # all go quiet; the next request trims back to the cap
    api.handle("POST", "/api/new", {"seed": 99})
    assert len(api.games) == 2


def test_disk_saves_expire_after_ttl_but_active_ones_survive(tmp_path):
    clock = Clock()
    api, store = make_api(tmp_path, clock)
    old = api.handle("POST", "/api/new", {"seed": 1})["game_id"]
    clock.advance(8 * DAY)
    live = api.handle("POST", "/api/new", {"seed": 2})["game_id"]
    assert store.prune() == [old]
    assert not (tmp_path / f"{old}.json").exists() and (tmp_path / f"{live}.json").exists()


def test_disk_cap_deletes_oldest_first_and_never_an_active_game(tmp_path):
    clock = Clock()
    store = SaveStore(tmp_path, max_saves=3, active=1800, prune_every=10**9, clock=clock)
    for i in range(6):
        store.store(f"{i:012x}", {"seed": i, "actions": []})
        clock.advance(3600)  # an hour apart: all idle except the newest
    assert store.prune() == [f"{i:012x}" for i in range(3)]
    assert sorted(p.stem for p in tmp_path.glob("*.json")) == [f"{i:012x}" for i in range(3, 6)]
    store.max_saves = 0
    clock.t -= 3600  # the newest save was written just now: it is mid-play
    gone = store.prune()
    assert f"{5:012x}" not in gone and (tmp_path / f"{5:012x}.json").exists()


def test_pruning_runs_automatically_every_n_writes(tmp_path):
    clock = Clock()
    store = SaveStore(tmp_path, max_saves=2, active=10, prune_every=5, clock=clock)
    for i in range(5):
        store.store(f"{i:012x}", {"seed": i, "actions": []})
        clock.advance(60)
    assert len(list(tmp_path.glob("*.json"))) == 2  # the 5th write triggered prune()
