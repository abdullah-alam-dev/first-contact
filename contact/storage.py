"""Bounded JSON save storage for server mode.

Every game action rewrites `<dir>/<gid>.json`, so an internet-facing server would otherwise grow
forever. SaveStore bounds it:

* TTL: a save untouched for `ttl` seconds (default 7 days) is deleted.
* Cap: if more than `max_saves` remain, the least recently touched are deleted first.
* Never mid-play: a save touched within `active` seconds (default 30 min) is never deleted, even
  if that leaves the directory over the cap. Touching = any write; mtime is the timestamp.

Pruning runs every `prune_every` writes (and can be called directly). The browser build does not
use this: there, saves live in the player's own localStorage.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Callable

DAY = 24 * 3600


class SaveStore:
    def __init__(self, directory: Path | Callable[[], Path], max_saves: int = 5000, ttl: float = 7 * DAY,
                 active: float = 1800, prune_every: int = 50, clock: Callable[[], float] = time.time):
        self._dir = directory if callable(directory) else (lambda: directory)
        self.max_saves, self.ttl, self.active, self.prune_every, self.clock = max_saves, ttl, active, prune_every, clock
        self.writes = 0

    @property
    def dir(self) -> Path:
        d = Path(self._dir())
        d.mkdir(parents=True, exist_ok=True)
        return d

    def load(self, gid: str) -> dict | None:
        path = self.dir / f"{gid}.json"  # gid is validated as 12 hex chars by the router
        return json.loads(path.read_text()) if path.exists() else None

    def store(self, gid: str, save: dict) -> None:
        path = self.dir / f"{gid}.json"
        path.write_text(json.dumps(save))
        now = self.clock()
        os.utime(path, (now, now))  # use our clock, so the policy is testable
        self.writes += 1
        if self.writes % self.prune_every == 0:
            self.prune()

    def prune(self) -> list[str]:
        """Apply TTL then the cap. Returns the game ids deleted."""
        now, removed = self.clock(), []
        files = sorted(self.dir.glob("*.json"), key=lambda p: p.stat().st_mtime)  # oldest first
        keep = []
        for p in files:
            age = now - p.stat().st_mtime
            if age > self.ttl and age > self.active:
                p.unlink(missing_ok=True)
                removed.append(p.stem)
            else:
                keep.append(p)
        excess = len(keep) - self.max_saves
        for p in keep:
            if excess <= 0:
                break
            if now - p.stat().st_mtime > self.active:  # never delete a game that is being played
                p.unlink(missing_ok=True)
                removed.append(p.stem)
                excess -= 1
        return removed
