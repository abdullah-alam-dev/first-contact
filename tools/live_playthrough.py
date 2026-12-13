"""Play a full game in real Chrome against a deployed site (or a local server), via Playwright.

    pip install playwright
    python -m tools.live_playthrough https://<user>.github.io/first-contact/ --seed 42
    python -m tools.live_playthrough http://127.0.0.1:8000/ --width 375 --height 740   # phone
    python -m tools.live_playthrough http://127.0.0.1:8000/ --keyboard                 # no mouse at all

The fair auto-player (tools/autoplay.py) decides every move from its own local mirror of the game.
Each move is performed in the page the way a player would (clicking objects, typing sentences,
pressing choices and arrows), and the page's state must match the mirror after every move.
Any console error, page error, failed request or HTTP error fails the run.

--width/--height: a phone viewport (touch, device pixel ratio 2). At every mission the run also checks
  that nothing overflows the screen and that every visible control is at least 24x24 px (WCAG 2.5.8).
--keyboard: every move uses only Tab, Shift+Tab, Enter, Space and typing. Each control that receives
  focus must show a visible focus indicator.

The alien speaks up by itself after 16 s of silence. A slow machine can take that long between moves,
which the mirror can't predict, so the timer only fires when the auto-player chooses to wait (`idle`).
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

GATE_IDLE = """{ const si = window.setInterval;
  window.setInterval = (f, ms, ...a) => String(f).includes('act("idle")')
    ? si(() => { if (window.__idleOk) f(); }, ms, ...a) : si(f, ms, ...a); }"""

LAYOUT = """() => { const W = innerWidth, over = [], small = [];
  const vis = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !e.closest('[hidden]'); };
  for (const e of document.querySelectorAll('#app *, #ending *')) {
    if (!vis(e) || e.closest('svg,#sky,#flies,.aurora,.fog,.ridge,#bank')) continue;  // the word bank scrolls sideways
    const r = e.getBoundingClientRect();
    if (r.right > W + 1 || r.left < -1) over.push((e.id ? '#' + e.id : e.tagName.toLowerCase() + '.' + [...e.classList].join('.')) + ` [${Math.round(r.left)}..${Math.round(r.right)}]`);
  }
  for (const e of document.querySelectorAll('button, input, [tabindex="0"]')) {
    if (!vis(e) || e.disabled) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 24 || r.height < 24) small.push((e.id ? '#' + e.id : e.className || e.tagName) + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  return {scrollW: document.documentElement.scrollWidth, W, over: [...new Set(over)], small: [...new Set(small)]}; }"""

FOCUS_VISIBLE = """() => { const e = document.activeElement; if (!e || e === document.body) return null;
  const cs = getComputedStyle(e), after = getComputedStyle(e, '::after');
  const ring = cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0;
  const glow = cs.boxShadow !== 'none' && e.id === 'inp';
  const objRing = e.classList.contains('obj') && after.borderTopStyle !== 'none' && parseFloat(after.borderTopWidth) >= 2;
  return {el: e.id ? '#' + e.id : e.tagName.toLowerCase() + '.' + e.className, visible: ring || glow || objRing}; }"""


def run(url: str, seed, headless: bool = True, shots: Path | None = None, width: int | None = None,
        height: int | None = None, keyboard: bool = False) -> dict:
    errors: list[str] = []
    stats = {"clicks": 0, "scripted": 0, "keys": 0, "layout": [], "no_focus_ring": set(), "focus_stops": {}}
    mobile = bool(width)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=headless)
        opts = {"viewport": {"width": width or 1440, "height": height or 900}}
        if mobile:
            opts.update(device_scale_factor=2, is_mobile=True, has_touch=True)
        page = browser.new_page(**opts)
        page.add_init_script(GATE_IDLE)
        page.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url} {r.failure}"))
        page.on("response", lambda r: r.status >= 400 and errors.append(f"HTTP {r.status}: {r.url}"))

        def press(key: str):
            page.keyboard.press(key)
            stats["keys"] += 1

        def tab_to(sel: str, limit: int = 600):
            """Move focus with Tab only until the target is focused; every stop must show focus."""
            for _ in range(limit):
                if page.evaluate("s => document.activeElement && document.activeElement.matches(s)", sel):
                    return
                press("Tab")
                f = page.evaluate(FOCUS_VISIBLE)
                if f:
                    stats["focus_stops"].setdefault(f["el"], len(stats["focus_stops"]))
                    if not f["visible"]:
                        stats["no_focus_ring"].add(f["el"])
            raise AssertionError(f"could not reach {sel} with Tab")

        t0 = time.time()
        page.goto(f"{url}?seed={seed}", wait_until="load")
        page.wait_for_function("!document.querySelector('#begin').disabled", timeout=300_000)
        boot = time.time() - t0
        if keyboard:
            tab_to("#begin")
            press("Enter")
        else:
            page.click("#begin")
        page.wait_for_function("document.querySelector('#dossier').textContent.length > 20", timeout=60_000)
        try:  # skip the typewriter dossier, as an impatient player would (if it hasn't finished already)
            if keyboard:
                press("Enter")
            else:
                page.click("#intro", timeout=1500)
        except Exception:
            pass
        page.wait_for_selector("#app.on", timeout=30_000)
        page.wait_for_function("S !== null", timeout=30_000)
        if shots:
            page.screenshot(path=str(shots / "live-start.png"))

        learner = Learner(seed)
        real_do = learner.do
        mission_seen = set()

        def tap_point(sel: str):
            """A point inside the control that is not covered by anything else, as a player would tap."""
            return page.evaluate("""sel => { const e = document.querySelector(sel); if (!e) return null;
              e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect();
              for (const fy of [.5, .35, .65, .2, .8]) for (const fx of [.5, .35, .65, .2, .8]) {
                const t = document.elementFromPoint(r.left + r.width * fx, r.top + r.height * fy);
                if (t && e.contains(t)) return {x: r.width * fx, y: r.height * fy}; }
              return null; }""", sel)

        def perform_keys(kind: str, kw: dict):
            if kind == "point":
                tab_to(f"#o-{kw['obj']}"); press("Enter")
            elif kind == "say":
                tab_to("#inp"); page.keyboard.type(kw["text"]); press("Enter")
            elif kind == "guess":
                tab_to(f".word .gbtn[data-f='{kw['form']}']"); press("Enter")
                page.keyboard.type(kw["meaning"]); press("Enter")
            elif kind == "choose":
                tab_to(f"#ov .choice[data-i='{kw['index']}']"); press(" ")  # Space activates buttons too
            elif kind == "move":
                tab_to(f"#ov .arrows button[data-d='{kw['dir']}']"); press("Enter")
            elif kind == "offer":
                for it in kw["items"]:
                    tab_to(f"#ov .st button[data-k='{it['key']}'][data-d='1']")
                    for _ in range(it["count"]):
                        press("Enter")  # focus stays on "+" while the satchel re-renders
                tab_to("#offer"); press("Enter")
            elif kind == "repeat":
                tab_to("#again"); press(" ")
            else:
                raise ValueError(kind)

        def perform_mouse(kind: str, kw: dict):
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
            elif kind == "offer" and all(tap_point(f"#ov .st button[data-k='{it['key']}'][data-d='1']") for it in kw["items"]):
                for it in kw["items"]:  # tap "+" once per item, then Offer
                    for _ in range(it["count"]):
                        plus = f"#ov .st button[data-k='{it['key']}'][data-d='1']"
                        page.click(plus, position=tap_point(plus), timeout=10_000)
                page.click("#offer", position=tap_point("#offer"), timeout=10_000)
                stats["clicks"] += 1
            elif sel and (pt := tap_point(sel)):
                page.click(sel, position=pt, timeout=10_000)
                stats["clicks"] += 1
            else:  # the offer satchel and guess forms: call the page's own action handler
                page.evaluate("([k, b]) => act(k, b)", [kind, kw])
                stats["scripted"] += 1
                stats.setdefault("scripted_moves", []).append(f"{kind} {kw.get('obj', kw.get('dir', ''))}".strip())

        def do(kind, **kw):
            out = real_do(kind, **kw)
            want = json.loads(json.dumps(out["state"]))
            page.wait_for_function("!busy", timeout=30_000)
            t = time.time()
            if kind == "idle":  # the player waits; the page's own quiet timer makes the alien speak up
                page.evaluate("window.__idleOk = true; lastAct = 0")
                page.wait_for_function(f"S.turn >= {want['turn']}", timeout=30_000)
                page.evaluate("window.__idleOk = false")
            elif keyboard:
                perform_keys(kind, kw)
            else:
                perform_mouse(kind, kw)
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
            m = got["mission"]["index"]
            if mobile and m not in mission_seen:  # audit the layout once per mission
                mission_seen.add(m)
                page.wait_for_timeout(600)
                lay = page.evaluate(LAYOUT)
                stats["layout"].append({"mission": m + 1, **lay})
                if shots:
                    page.screenshot(path=str(shots / f"{width}-mission{m + 1}.png"), full_page=True)
            return out

        learner.do = do
        if keyboard:  # the auto-player never guesses; make one real guess so the guess form is covered
            e = learner.g.book.entries.get("hello")
            if e and e["status"] != "confirmed":
                learner.do("guess", form=learner.g.lang.forms["hello"], meaning="hello")
        learner.play()
        page.wait_for_selector("#ending", state="visible", timeout=60_000)
        state = page.evaluate("S")
        if mobile:
            page.wait_for_timeout(1500)
            stats["layout"].append({"mission": "ending", **page.evaluate(LAYOUT)})
        if keyboard:
            stats["ending_focus"] = page.evaluate("document.activeElement.id")
        if shots:
            page.wait_for_timeout(2500)
            page.screenshot(path=str(shots / f"live-ending{'-' + str(width) if width else ''}.png"))

        page.goto(f"{url}?resume=1", wait_until="load")  # the save survives a reload (localStorage)
        page.wait_for_function("typeof S !== 'undefined' && S !== null && S.ending", timeout=300_000)
        resumed = page.evaluate("S.ending.title")
        browser.close()
    stats["no_focus_ring"] = sorted(stats["no_focus_ring"])
    stats["tab_order"] = list(stats["focus_stops"])
    stats["focus_stops"] = len(stats["focus_stops"])
    return {"seed": seed, "boot_s": round(boot, 1), "turns": state["turn"], "ending": state["ending"],
            "missions": [(m["title"], m["done"]) for m in state["missions"]], "resumed": resumed,
            "errors": errors, **stats}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--seed", action="append", default=[])
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--shots", type=Path)
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--keyboard", action="store_true")
    a = ap.parse_args()
    ok = True
    for s in a.seed or ["42"]:
        seed = int(s) if s.lstrip("-").isdigit() else s
        r = run(a.url, seed, headless=not a.headed, shots=a.shots, width=a.width, height=a.height, keyboard=a.keyboard)
        e = r["ending"]
        how = (f"{r['keys']} key presses, no mouse" if a.keyboard
               else f"{r['clicks']} real clicks/typing, {r['scripted']} via the page's act()")
        print(f"seed {seed}{f' at {a.width}x{a.height}' if a.width else ''}: engine ready in {r['boot_s']} s; "
              f"{r['turns']} turns ({how}); slowest move {r.get('slowest_s')} s")
        if r.get("scripted_moves"):
            print(f"  not clicked directly (no on-screen control, or covered): {r['scripted_moves']}")
        print(f"  missions: {r['missions']}")
        print(f"  ENDING: {e['title']}, fluency {e['fluency']} ({e['grade']}), trust {e['trust']}; "
              f"after reload: {r['resumed']}")
        bad_layout = [x for x in r["layout"] if x["over"] or x["small"] or x["scrollW"] > x["W"]]
        if a.width:
            print(f"  layout checks: {len(r['layout'])} screens, {len(bad_layout)} with overflow or controls under 24 px")
            for x in bad_layout:
                print("   ", x)
        if a.keyboard:
            print(f"  keyboard: {r['focus_stops']} distinct focus stops, without a visible focus indicator: "
                  f"{r['no_focus_ring'] or 'none'}; focus on the ending card: #{r['ending_focus']}")
            print(f"  tab order (first time each control was reached): {r['tab_order']}")
        print(f"  errors: {len(r['errors'])}")
        for err in r["errors"]:
            print("   ", err)
        ok = (ok and not r["errors"] and r["resumed"] == e["title"] and all(d for _, d in r["missions"])
              and not bad_layout and not r["no_focus_ring"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
