"""Record docs/first-contact.gif from real gameplay (needs: pip install playwright pillow).

    uvicorn app:app --port 8000 &
    python -m tools.record_gif http://127.0.0.1:8000/ docs/first-contact.gif

The fair auto-player plays seed 42 through the real UI (clicks and typing, as in live_playthrough)
and one real guess is made early. Frames are screenshots taken while the game runs: first words,
the guess landing, the trade, the warning, then the ending card. Nothing is staged or edited.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from tools.autoplay import Learner  # noqa: E402
from tools.live_playthrough import GATE_IDLE  # noqa: E402

WIDTH = 760  # output width in pixels


def main():
    url, out = sys.argv[1].rstrip("/") + "/", Path(sys.argv[2])
    frames: list[tuple[Image.Image, int]] = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        page = b.new_page(viewport={"width": 1280, "height": 720})
        page.add_init_script(GATE_IDLE)

        def grab(ms: int = 500, n: int = 1, gap: int = 450):
            for _ in range(n):
                img = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB")
                frames.append((img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS), ms))
                page.wait_for_timeout(gap)

        page.goto(f"{url}?seed=42")
        page.wait_for_timeout(4200)  # the title fades in
        grab(1400)
        page.click("#begin")
        page.wait_for_function("document.querySelector('#dossier').textContent.length > 120", timeout=60_000)
        grab(1600)
        page.wait_for_selector("#app.on", timeout=60_000)
        page.wait_for_function("S !== null")
        page.wait_for_timeout(1200)
        grab(900)

        learner, real = Learner(42), None
        real = learner.do
        budget = {"first_words": 9, "trade": 5, "warning": 4}
        shot = {"n": 0}

        def do(kind, **kw):
            out_ = real(kind, **kw)
            mission = learner.g.mission.key if not learner.g.ending else "end"
            page.wait_for_function("!busy")
            if kind == "idle":
                page.evaluate("window.__idleOk = true; lastAct = 0")
            elif kind == "say":
                page.fill("#inp", kw["text"]); page.wait_for_timeout(250)
                if budget.get(mission, 0) > 0:
                    grab(700)  # show what the player typed
                page.press("#inp", "Enter")
            elif kind == "point":
                page.click(f"#o-{kw['obj']}")
            elif kind == "choose":
                page.click(f"#ov .choice[data-i='{kw['index']}']")
            elif kind == "guess":
                page.click(f".word .gbtn[data-f='{kw['form']}']"); page.keyboard.type(kw["meaning"], delay=60)
                grab(900)
                page.keyboard.press("Enter")
            else:
                page.evaluate("([k, b]) => act(k, b)", [kind, kw])
            page.wait_for_function(f"S.turn >= {learner.g.turn} && !busy", timeout=30_000)
            page.evaluate("window.__idleOk = false")
            if budget.get(mission, 0) > 0:
                budget[mission] -= 1
                page.wait_for_timeout(700)
                grab(650, n=3 if kind != "guess" else 4, gap=520)
            shot["n"] += 1
            return out_

        learner.do = do
        form = learner.g.lang.forms["hello"]
        learner.do("guess", form=form, meaning="hello")  # a real guess: the alien nods, the word is confirmed
        learner.play()
        page.wait_for_selector("#ending", state="visible", timeout=60_000)
        page.wait_for_timeout(1800)
        grab(4000)
        b.close()

    first, *rest = [f for f, _ in frames]
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in [first, *rest]]
    out.parent.mkdir(parents=True, exist_ok=True)
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=[d for _, d in frames], loop=0, optimize=True, disposal=1)
    size = out.stat().st_size
    secs = sum(d for _, d in frames) / 1000
    print(f"{out}: {len(frames)} frames, {secs:.0f} s, {size / 1e6:.2f} MB, {frames[0][0].size[0]}x{frames[0][0].size[1]}")


if __name__ == "__main__":
    main()
