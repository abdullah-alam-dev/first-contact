"""Play a full game in real Chrome against a deployed site (or a local static build), via Playwright.

    pip install playwright
    python -m tools.live_playthrough https://<user>.github.io/first-contact/ --seed 42

The fair auto-player (tools/autoplay.py) decides every move from its own local mirror of the game.
Each move is performed in the page the way a player would (clicking objects, typing sentences,
pressing choices and arrows), and the page's state must match the mirror after every move.
Any console error, page error, failed request or HTTP error fails the run.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright  # noqa: E402

from tools.autoplay import Learner  # noqa: E402


def run(url: str, seed, headless: bool = True, shots: Path | None = None) -> dict:
    errors: list[str] = []
    stats = {"clicks": 0, "scripted": 0}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=headless)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        # The alien speaks up on its own after 16 s of silence. That depends on wall-clock time, so the
        # mirror can't predict it; switch that one timer off (idle is covered by the unit and API tests).
        page.add_init_script("""{ const si = window.setInterval;
            window.setInterval = (f, ms, ...a) => String(f).includes('act("idle")') ? 0 : si(f, ms, ...a); }""")
        page.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url} {r.failure}"))
        page.on("response", lambda r: r.status >= 400 and errors.append(f"HTTP {r.status}: {r.url}"))

        t0 = time.time()
        page.goto(f"{url}?seed={seed}", wait_until="load")
        page.wait_for_function("!document.querySelector('#begin').disabled", timeout=180_000)
        boot = time.time() - t0
        page.click("#begin")
        page.wait_for_function("document.querySelector('#dossier').textContent.length > 20", timeout=60_000)
        try:  # skip the typewriter dossier, as an impatient player would (if it hasn't finished already)
            page.click("#intro", timeout=1500)
        except Exception:
            pass
        page.wait_for_selector("#app.on", timeout=30_000)
        page.wait_for_function("S !== null", timeout=30_000)
        if shots:
            page.screenshot(path=str(shots / "live-start.png"))

        learner = Learner(seed)
        real_do = learner.do

        def clickable(sel: str) -> bool:  # visible, enabled and not covered by another panel
            loc = page.locator(sel)
            if loc.count() != 1:
                return False
            try:
                loc.click(trial=True, timeout=1500)
                return True
            except Exception:
                return False

        def perform(kind: str, kw: dict):
            sel = None
            if kind == "point":
                sel = f"#o-{kw['obj']}"
            elif kind == "choose":
                sel = f"#ov .choice[data-i='{kw['index']}']"
            elif kind == "move":
                sel = f"#ov .arrows button[data-d='{kw['dir']}']"
            elif kind == "repeat":
                sel = "#again"
            if kind == "say":  # type it and press Enter (the autocomplete popup can cover the send button)
                page.fill("#inp", kw["text"])
                page.press("#inp", "Enter")
                stats["clicks"] += 1
            elif sel and clickable(sel):
                page.click(sel)
                stats["clicks"] += 1
            else:  # the offer satchel and guess forms: call the page's own action handler
                page.evaluate("([k, b]) => act(k, b)", [kind, kw])
                stats["scripted"] += 1

        def do(kind, **kw):
            out = real_do(kind, **kw)
            want = json.loads(json.dumps(out["state"]))
            page.wait_for_function("!busy", timeout=30_000)
            t = time.time()
            perform(kind, kw)
            page.wait_for_function(f"S.turn >= {want['turn']} && !busy", timeout=30_000)
            stats["slowest_s"] = round(max(stats.get("slowest_s", 0), time.time() - t), 2)
            got = page.evaluate("S")
            if got["log"] != want["log"] or got["scores"] != want["scores"]:
                diff = next((i for i, (a, b) in enumerate(zip(got["log"], want["log"])) if a != b),
                            min(len(got["log"]), len(want["log"])))
                raise AssertionError(
                    f"page diverged from the engine at turn {want['turn']} ({kind} {kw}): seed {got['seed']!r}, "
                    f"turn {got['turn']}, log entry {diff}:\n page:   {got['log'][diff:diff + 2]}\n engine: "
                    f"{want['log'][diff:diff + 2]}\n scores {got['scores']} vs {want['scores']}")
            return out

        learner.do = do
        learner.play()
        page.wait_for_selector("#ending", state="visible", timeout=60_000)
        state = page.evaluate("S")
        if shots:
            page.wait_for_timeout(2500)
            page.screenshot(path=str(shots / "live-ending.png"))

        page.goto(f"{url}?resume=1", wait_until="load")  # the save survives a reload (localStorage)
        page.wait_for_function("typeof S !== 'undefined' && S !== null && S.ending", timeout=180_000)
        resumed = page.evaluate("S.ending.title")
        browser.close()
    return {"seed": seed, "boot_s": round(boot, 1), "turns": state["turn"], "ending": state["ending"],
            "missions": [(m["title"], m["done"]) for m in state["missions"]], "resumed": resumed,
            "errors": errors, **stats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--seed", action="append", default=[])
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--shots", type=Path)
    a = ap.parse_args()
    ok = True
    for s in a.seed or ["42"]:
        seed = int(s) if s.lstrip("-").isdigit() else s
        r = run(a.url, seed, headless=not a.headed, shots=a.shots)
        e = r["ending"]
        print(f"seed {seed}: engine ready in {r['boot_s']} s; {r['turns']} turns "
              f"({r['clicks']} real clicks/typing, {r['scripted']} via the page's act()); "
              f"slowest move {r.get('slowest_s')} s")
        print(f"  missions: {r['missions']}")
        print(f"  ENDING: {e['title']}, fluency {e['fluency']} ({e['grade']}), trust {e['trust']}; "
              f"after reload: {r['resumed']}")
        print(f"  errors: {len(r['errors'])}")
        for err in r["errors"]:
            print("   ", err)
        ok = ok and not r["errors"] and r["resumed"] == e["title"] and all(d for _, d in r["missions"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
