"""Browser audits that complement tools/live_playthrough.py (needs: pip install playwright axe-playwright-python).

    uvicorn app:app --port 8000 &
    python -m tools.ui_audit http://127.0.0.1:8000/

1. axe-core (WCAG 2.x A/AA rules, including colour contrast) on the intro, a mid-game screen on
   desktop and at 375 px, and the ending card. Any violation fails the audit.
2. prefers-reduced-motion: no infinite CSS animations run, the intro starfield is still, and the
   intro text is fully visible without its fade-in.
3. First load of the static build with the CDN blocked: the boot status must turn into a clear error
   with a Retry button (not hang), and Retry must recover once the CDN is reachable again. The static
   site is built and served locally for this; Pyodide itself comes from the real CDN.
"""
from __future__ import annotations

import functools
import json
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from axe_playwright_python.sync_playwright import Axe  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from tools.autoplay import Learner  # noqa: E402
from tools.build_static import build  # noqa: E402

WCAG = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]}}


def post(base: str, path: str, body: dict) -> dict:
    req = urllib.request.Request(base.rstrip("/") + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def saved_games(base: str) -> tuple[str, str]:
    mid = Learner(42)
    while mid.g.mission.key != "warning":  # stop inside mission 3: the overlay with choices is showing
        getattr(mid, "m_" + mid.g.mission.key)(mid.state["mission"]["ui"])
    end = Learner(42)
    end.play()
    return post(base, "/api/load", {"save": mid.g.save()})["game_id"], post(base, "/api/load", {"save": end.g.save()})["game_id"]


def axe_scan(p, url: str, wait: str, viewport=(1440, 900), mobile=False) -> dict:
    b = p.chromium.launch(channel="chrome")
    opts = {"viewport": {"width": viewport[0], "height": viewport[1]}}
    if mobile:
        opts.update(device_scale_factor=2, is_mobile=True, has_touch=True)
    page = b.new_page(**opts)
    page.emulate_media(reduced_motion="reduce")  # settle animations so contrast is measured on final colours
    page.goto(url)
    page.wait_for_selector(wait, state="visible", timeout=60_000)
    page.wait_for_timeout(1500)
    res = Axe().run(page, options=WCAG).response
    b.close()
    return {"violations": [{"id": v["id"], "impact": v["impact"], "nodes": len(v["nodes"]),
                            "example": v["nodes"][0]["html"][:140], "why": v["nodes"][0]["failureSummary"][:240]}
                           for v in res["violations"]],
            "passes": len(res["passes"]),
            "contrast_incomplete": sum(len(v["nodes"]) for v in res["incomplete"] if v["id"] == "color-contrast")}


def reduced_motion(p, base: str, gid: str) -> dict:
    b = p.chromium.launch(channel="chrome")
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.emulate_media(reduced_motion="reduce")
    page.goto(base)
    page.wait_for_timeout(1200)
    a = page.evaluate("document.querySelector('#introStars').toDataURL()")
    page.wait_for_timeout(700)
    still = a == page.evaluate("document.querySelector('#introStars').toDataURL()")
    title_opacity = page.evaluate("getComputedStyle(document.querySelector('.introInner h1')).opacity")
    page.goto(f"{base}?game={gid}")
    page.wait_for_selector("#app.on")
    page.wait_for_timeout(2500)
    running = page.evaluate("""document.getAnimations().filter(a => a.playState === 'running')
        .map(a => (a.animationName || a.transitionProperty || 'anim') + ':' + a.effect.getComputedTiming().iterations)""")
    infinite = [r for r in running if r.endswith(":Infinity")]
    b.close()
    return {"starfield_still": still, "intro_title_opacity": title_opacity, "running_animations": running,
            "infinite_animations": infinite}


@functools.lru_cache(None)
def static_site() -> str:
    out = Path(tempfile.mkdtemp(prefix="fc-site-"))
    build(out)
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = functools.partial(Quiet, directory=str(out))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_port}/"


def cdn_failure(p, block: str) -> dict:
    """Block the CDN (all of it, or only the WebAssembly), expect a clear error, then retry and recover."""
    url = static_site()
    b = p.chromium.launch(channel="chrome")
    page = b.new_page(viewport={"width": 1280, "height": 800})
    page.add_init_script("""window.__stages = []; new MutationObserver(() => {
        const t = document.querySelector('#bootMsg')?.textContent; if (t && window.__stages.at(-1) !== t) window.__stages.push(t);
      }).observe(document, {subtree: true, childList: true, characterData: true});""")
    pattern = "**/cdn.jsdelivr.net/**" if block == "cdn" else "**/*.wasm"
    page.route(pattern, lambda route: route.abort("blockedbyclient"))
    t0 = time.time()
    page.goto(url, wait_until="domcontentloaded", timeout=120_000)
    page.wait_for_selector("#boot.err", timeout=300_000)
    failed_after = round(time.time() - t0, 1)
    msg = page.inner_text("#bootMsg")
    retry_visible, retry_focused = page.is_visible("#retry"), page.evaluate("document.activeElement.id") == "retry"
    begin_disabled = page.evaluate("document.querySelector('#begin').disabled")
    page.unroute(pattern)
    t1 = time.time()
    page.keyboard.press("Enter")  # Retry has focus
    page.wait_for_function("!document.querySelector('#begin').disabled", timeout=300_000)
    recovered_after = round(time.time() - t1, 1)
    page.click("#begin")
    page.wait_for_function("typeof S !== 'undefined' && S !== null", timeout=120_000)
    started = page.evaluate("S.turn === 0 && S.language.name.length > 0")
    stages = page.evaluate("window.__stages")
    b.close()
    return {"blocked": block, "error_after_s": failed_after, "message": msg, "retry_visible": retry_visible,
            "retry_focused": retry_focused, "begin_disabled_while_failed": begin_disabled,
            "recovered_after_s": recovered_after, "game_started": started, "stages": stages}


def main():
    base = sys.argv[1].rstrip("/") + "/"
    mid, end = saved_games(base)
    ok = True
    with sync_playwright() as p:
        scans = {
            "intro (desktop)": axe_scan(p, base, "#begin"),
            "mission 3 (desktop)": axe_scan(p, f"{base}?game={mid}", "#app.on"),
            "mission 3 (375 px)": axe_scan(p, f"{base}?game={mid}", "#app.on", (375, 740), mobile=True),
            "ending card": axe_scan(p, f"{base}?game={end}", "#ending"),
        }
        for name, r in scans.items():
            print(f"axe {name}: {len(r['violations'])} violations, {r['passes']} rules passed, "
                  f"{r['contrast_incomplete']} contrast checks axe could not decide (gradients/overlaps)")
            for v in r["violations"]:
                print(f"    {v['id']} ({v['impact']}, {v['nodes']} nodes) e.g. {v['example']}\n      {v['why']}")
            ok = ok and not r["violations"]
        rm = reduced_motion(p, base, mid)
        print(f"reduced motion: starfield still={rm['starfield_still']}, intro title opacity={rm['intro_title_opacity']}, "
              f"infinite animations running={rm['infinite_animations'] or 'none'}, any running={len(rm['running_animations'])}")
        ok = ok and rm["starfield_still"] and rm["intro_title_opacity"] == "1" and not rm["infinite_animations"]
        for block in ("cdn", "wasm"):
            r = cdn_failure(p, block)
            print(f"blocked {block}: error shown after {r['error_after_s']} s: \"{r['message']}\"")
            print(f"    retry visible={r['retry_visible']} focused={r['retry_focused']}, Make contact disabled={r['begin_disabled_while_failed']}; "
                  f"after unblocking, Retry recovered in {r['recovered_after_s']} s, game started={r['game_started']}")
            print(f"    progress stages seen: {r['stages']}")
            ok = ok and r["retry_visible"] and r["retry_focused"] and r["game_started"] and r["begin_disabled_while_failed"]
    print("AUDIT", "PASSED" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
