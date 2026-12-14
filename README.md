<div align="center">

<a href="https://abdullah-alam-dev.github.io/first-contact/"><img src="docs/banner.svg" alt="FIRST CONTACT: an alien is trying to talk to you. Learn its language." width="100%"></a>

# 👽 FIRST CONTACT

### *No translator. No dictionary. No walkthrough.*
### An alien is trying to talk to you — in a language that did not exist until you opened the game.

> It raises a hand. **`shia.`**
> You point at a green crystal. It names it, slowly: **`faamat`** — *crystal*.
> Ninety seconds later, it asks *you* a question. And you answer. In its language.

<br>

<a href="https://abdullah-alam-dev.github.io/first-contact/"><img src="https://img.shields.io/badge/%E2%96%B6%20%20PLAY%20NOW-in%20your%20browser%2C%20free-7fe3ff?style=for-the-badge&labelColor=0a1224" alt="Play now, in your browser, free" height="44"></a>

### 👉 **[abdullah-alam-dev.github.io/first-contact](https://abdullah-alam-dev.github.io/first-contact/)**

**No download. No sign-up. No API key.** &nbsp;·&nbsp; Works on phones &nbsp;·&nbsp; Playable with the keyboard alone

[![CI and deploy](https://github.com/abdullah-alam-dev/first-contact/actions/workflows/ci.yml/badge.svg)](https://github.com/abdullah-alam-dev/first-contact/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-88%20passing-2ea44f?logo=pytest&logoColor=white)](#-the-proof)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Runs in the browser](https://img.shields.io/badge/runs%20in%20your%20browser-Pyodide-ffcf6b)](https://pyodide.org)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

| 🧬 **120** | 🔀 **6** | ✅ **5,000 / 5,000** | 🎯 **5** | 🌌 **4** | 🧪 **88** |
|:-:|:-:|:-:|:-:|:-:|:-:|
| words in every generated language | possible word orders (SVO → OSV) | generated sentences parse back exactly | missions, from greeting to goodbye | endings, earned by fluency and trust | automated tests, run by CI on every push |

**[Why it's different](#-why-this-is-different)** · **[Eight languages](#-same-question-eight-different-languages)** · **[First 60 seconds](#-your-first-60-seconds)** · **[Missions](#-five-missions-four-endings-one-question)** · **[How it works](#-how-it-works)** · **[The proof](#-the-proof)** · **[Quickstart](#-quickstart)** · **[Architecture](#-architecture)** · **[Limitations](#-honest-limitations)** · **[Roadmap](#-whats-next)**

</div>

<div align="center">
<img src="docs/readme/signal-hero.svg" alt="Animated alien signal waves and morphing seed-42 words — shia, faamat, khumithi, mat lie laa — over a twinkling starfield: No translator. No dictionary. No walkthrough." width="100%">
</div>

<br>

<div align="center">

<a href="https://abdullah-alam-dev.github.io/first-contact/"><img src="docs/first-contact.gif" alt="Real gameplay, seed 42: first words, a guess landing, the trade, the warning, the ending card" width="92%"></a>

<sub>Real gameplay, not a mock-up: a seed-42 game recorded straight from the browser. Click it to play your own.</sub>

</div>

---

## 🤯 Why this is different

Most "alien language" games hand you a cipher: English wearing a costume. FIRST CONTACT generates the language itself — then makes you *live* in it.

<table>
<tr>
<td width="33%" valign="top">

### 🧬 A language that didn't exist a second ago

Every seed generates a complete language: a sound system, **120 words**, and a grammar with its own word order, plurals and question words. It isn't a cipher of English. It is a structured language that a real parser understands, and **5,000 out of 5,000** generated test sentences parse back to exactly what they meant.

</td>
<td width="33%" valign="top">

### 🗣️ It understands you, and corrects you

Type a sentence with the words in the wrong order and the alien still understands you, then **says it back correctly**, the way a parent corrects a child. Its feelings (trust, fear, curiosity, patience, joy) show in its skin, its eyes, its posture and a synthesised voice that trembles when it is scared.

</td>
<td width="33%" valign="top">

### 🐍 Real Python, running in your browser

The live site has **no server at all**. The same Python engine that powers the FastAPI version runs inside your browser through WebAssembly ([Pyodide](https://pyodide.org)), and your save lives on your own device. Every push to `master` is tested and deployed automatically.

</td>
</tr>
</table>

You learn it the way a child would — by pointing, listening and guessing — then use it to trade, to survive, to save a life, and to answer the one question that matters.

---

## 🌍 Same question. Eight different languages.

*"Will you remember us?"* is the last thing the alien asks you. Here it is in eight languages, each generated from a different seed by this engine. Count the word orders.

<div align="center">
<img src="docs/readme/word-order-orbit.svg" alt="Animated subject, verb and object nodes with a travelling signal pulse, as the six possible word orders — SVO, SOV, VSO, VOS, OVS, OSV — light up in turn" width="100%">
</div>

| Seed | Language | Speaker | Word order | *"Will you remember us?"* | *"I will remember you."* |
|:-:|---|---|:-:|---|---|
| `42` | **Shoumexaat** | Xaase | VSO | `mat tse xaat she qut` | `tse xaat shut she` |
| `2026` | **Tiniyaa** | Haura | VSO | `ri au hauraut khat hau` | `au hauraut na khat` |
| `7` | **Mavooxook** | Xoozesok | OSV | `ma xa vu xu kookoo` | `vu xes xu kookoo` |
| `1` | **Kiikirbaa** | Berhaar | SOV | `raak hi qerbiik wiir tsar` | `quk raak qerbiik wiir` |
| `99` | **Tukqektek** | Gohe | VOS | `shek neto ka ho gu` | `shek neto ho ko` |
| `nebula` | **Kematsai** | Ekas | OSV | `xak mei xeimxa sei bi` | `mei be xeimxa sei` |
| `1234` | **Tetsaha** | Gesshiigo | OSV | `yo ii tse tiis hiida` | `tse sas tiis hiida` |
| `31337` | **Kiokutse** | Xeno | VSO | `zha ya qeavea shun si` | `ya qeavea dii shun` |

<sub>Every line above is real output (<code>python -m tools.sample &lt;seed&gt;</code> prints any language). Type any seed on the title screen to meet that alien, or leave it blank for one nobody has met.</sub>

---

## ⏱ Your first 60 seconds

> It raises a hand. **`shia.`**
>
> You point at a green crystal. It names it, slowly: **`faamat`** — *crystal*. The word lands in your phrasebook, confirmed.
>
> You point at the water. **`taakhaakhou.`** At the fire. **`khumithi.`**
>
> Then it looks at you and asks something: **`mat lie laa`** — *(question)? it? what?* At first these are hunches, not certainties. It is asking *you* what something is called.
>
> You answer with a word you learned ninety seconds ago. It understands. Its skin warms toward gold.

That exchange is real gameplay from seed 42. On your seed, every word is different.

| 🤝 The Trade | ⚠️ The Warning | 🧭 The Rescue |
|:---:|:---:|:---:|
| ![The Trade](docs/trade.png) | ![The Warning](docs/warning.png) | ![The Rescue](docs/rescue.png) |

---

## 🎯 Five missions. Four endings. One question.

<div align="center">
<img src="docs/readme/four-endings.svg" alt="Animated signal paths from one glowing source to the four endings — Kinship, The Envoy, Friends Without Words and Static — each lighting up in turn" width="100%">
</div>

| | Mission | What it asks of you |
|:-:|---|---|
| **1** | **First Words** | Return its greeting, learn names by pointing, answer *"what is this?"* |
| **2** | **The Trade** | Give it exactly what it asks for (*"two gold fruits"*), then ask for one of its treasures, in its language. |
| **3** | **The Warning** | The ground shakes and it shouts a warning. The choices differ in exactly what you must decode: negation, colour, verb, direction. |
| **4** | **The Rescue** | Follow its directions down a canyon, then *give* directions, in its language, to guide it blind to its trapped child. |
| **5** | **The Question** | It asks something that matters. Answer with a full sentence, in its words. Yes or no, but mean it. |

Your **fluency** and its **trust** decide the ending: 🌌 **Kinship** (it gives you a name in its own language) · 🏛 **The Envoy** · 🤲 **Friends Without Words** · 📡 **Static**. You get a grade from S to D and a result card to download and share.

<div align="center">
<img src="docs/ending.png" alt="Ending screen and shareable result card" width="80%">
</div>

---

## 🔭 How it works

```mermaid
flowchart LR
    SEED["🌱 A seed<br/>(yours, or one nobody has met)"] --> LANG["🧬 Language engine<br/>sounds · 120 words · grammar"]
    SEED --> ALIEN["👽 The alien<br/>personality · 5 emotions · voice"]
    LANG --> TALK["🗣️ Real conversation<br/>realize ⇄ parse, with corrections"]
    ALIEN --> TALK
    TALK --> BOOK["📖 Your phrasebook<br/>heard → hunch → confirmed"]
    BOOK --> MISSIONS["🎯 Five missions<br/>trade · warning · rescue · question"]
    MISSIONS --> END["🌌 Four endings<br/>fluency + trust decide"]
    SAVE["💾 Save = {seed, actions}<br/>replayed, never out of sync"] -.-> TALK
```

**The language is real, and it is structured.** Meanings are objects, not strings:

```python
Meaning(subj=NP("you"), verb="remember", obj=NP("we"), tense="future", q=True)
```

`realize(meaning)` turns a meaning into an alien sentence; `parse(sentence)` recovers it. For every well-formed meaning, **`parse(realize(m)) == m`** — checked on 5,000 random sentences across ten seeds. The parser also forgives learners: given the wrong word order or a missing subject, it works out what you meant and returns the corrected sentence, which the alien says back to you.

**The alien never speaks English.** Its English presence is only narration of what you *see* it do — gestures, skin colour, posture — the same context a child gets from a parent. Translations appear only for words you have actually learned, even in old lines of the transcript, so you can watch your own understanding grow.

**Everything is deterministic.** The same seed always gives the same language and the same alien, and a save is only `{seed, actions}` replayed against the engine — so saves can't drift out of sync, and any game can be reproduced exactly.

---

## 📊 The proof

Claims are cheap. Here is what was actually measured — and, in [Honest limitations](#-honest-limitations), what was not.

<div align="center">

| 🧪 **88** | ✅ **5,000 / 5,000** | 🤖 **120 / 120** | ♿ **0** | 🌐 **0** | 📱 **320 px** |
|:-:|:-:|:-:|:-:|:-:|:-:|
| automated tests, run by CI on every push | generated sentences parse back exactly | automated games reach an ending | axe-core WCAG 2.2 A/AA violations | browser errors in full games on the live site | narrowest phone screen with a full game played by real taps |

</div>

| What was checked | How | Result |
|---|---|---|
| Language round-trip | 5,000 random generated sentences across ten seeds, `parse(realize(m)) == m` | **5,000 / 5,000 exact** |
| A learner can actually learn it | A *fair* auto-player that only uses words its phrasebook has revealed, playing every mission | Confirms its 10th word on its 8th action; reaches **Kinship** on seeds 42, 2026 and 7 |
| Games always end | Sweep of 120 automated games (60 seeds, careful and careless learners) | **120 / 120 reached an ending** |
| Care matters | The same auto-player at 35% care | Lands on *The Envoy* or *Static* — the ending really does move |
| The live site, for real | Full games in Chrome: desktop, 375 px and 320 px with every move a real tap, and keyboard alone with no mouse | **0 console, page or network errors** (each run fails on any) |
| Accessibility | axe-core on the intro, a mission screen (desktop and 375 px) and the ending card | **0 WCAG 2.2 A/AA violations** |

| Seed | Language | 10th word confirmed | First-try comprehension | Ending (fair auto-player) |
|:-:|---|:-:|:-:|---|
| 42 | Shoumexaat | action 8 | 7 / 10 | 🌌 Kinship, fluency 76 (B), trust 100 |
| 2026 | Tiniyaa | action 8 | 7 / 10 | 🌌 Kinship, fluency 75 (B), trust 92 |
| 7 | Mavooxook | action 8 | 5 / 9 | 🌌 Kinship, fluency 73 (B), trust 100 |

**Honest takeaways:** the round-trip guarantee is exact, but it is a guarantee about *this* grammar — 120 concepts, numbers 1–5, no relative clauses yet (see the roadmap). The auto-player proves the game is learnable and completable, not that it is easy for every human; first-try comprehension of 5–7 out of 10 is the game working as intended, not a flawless score. And the accessibility result comes with the caveats below.

<details>
<summary><b>🧪 Verify every claim on this page yourself</b></summary>

<br>

```bash
pytest                                        # 88 tests
python -m tools.autoplay 42 2026 --verbose    # a fair learner plays every mission headlessly
python -m tools.autoplay 42 --skill 0.35      # ...or a careless one (watch the ending change)
uvicorn app:app --port 8000 &
python -m tools.api_playthrough 42 2026       # full games over HTTP, checked step by step

pip install playwright axe-playwright-python pillow
python -m tools.live_playthrough https://abdullah-alam-dev.github.io/first-contact/            # live site, desktop
python -m tools.live_playthrough http://127.0.0.1:8000/ --width 320 --height 568              # small phone
python -m tools.live_playthrough http://127.0.0.1:8000/ --keyboard                            # no mouse
python -m tools.ui_audit http://127.0.0.1:8000/       # axe-core, reduced motion, blocked-CDN recovery
```

</details>

---

## 🚀 Quickstart

**Just play:** **[abdullah-alam-dev.github.io/first-contact](https://abdullah-alam-dev.github.io/first-contact/)** — no install, no key, no server. Open `?seed=42` to meet the alien from this page.

**Run it yourself** (Python 3.11+; no API key, no database, no build step):

```bash
git clone https://github.com/abdullah-alam-dev/first-contact.git
cd first-contact
pip install -r requirements.txt
uvicorn app:app          # open http://localhost:8000
```

Optional: set `GEMINI_API_KEY` (and `GEMINI_MODEL`, default `gemini-2.5-flash`) to have Gemini write the alien's opening dossier. **Gemini never speaks for the alien**: it only writes English flavour text about it, and every alien word comes from the local engine.

<details>
<summary><b>🌐 Build the no-server static site</b></summary>

<br>

```bash
python -m tools.build_static dist        # build the static site
python -m http.server -d dist 8765       # preview it at http://localhost:8765
```

On every push to `master`, [GitHub Actions](.github/workflows/ci.yml) runs the tests, builds the site with `tools/build_static.py` and publishes it to the `gh-pages` branch.

</details>

---

## 🏗 Architecture

One engine, two runtimes. Every game route lives in a framework-free router; the FastAPI server and the browser build both call it, so the website and the server run **identical code**.

```mermaid
flowchart LR
    UI["🖥️ static/index.html<br/>vanilla JS · SVG alien · WebAudio voice"] -->|"fetch (server)"| APP["app.py<br/>FastAPI adapter"]
    UI -->|"web.handle() in Pyodide<br/>(live site, no server)"| WEB["web.py<br/>browser router"]
    APP --> API["contact/api.py<br/>framework-free router"]
    WEB --> API
    API --> ENGINE["contact/<br/>language · alien · phrasebook<br/>missions · game · lore · storage"]
```

```
app.py                 FastAPI: adapts the router to HTTP, bounded JSON autosaves
web.py                 browser router for the static build (runs in Pyodide, saves to localStorage)
contact/
  api.py               framework-free API router shared by app.py and web.py
  language.py          sounds, vocabulary, grammar, realize/parse, English glosses
  alien.py             personality, emotions, narration, speech
  phrasebook.py        discovery (heard → hunch → confirmed), guesses, grammar breakthroughs
  missions.py          the five missions
  game.py              scene, actions, scoring, endings, replayable saves
  lore.py              local dossier + optional Gemini flavour text
  storage.py           bounded save storage for the server (TTL + cap, never evicts an active game)
static/index.html      the whole frontend: HTML/CSS/vanilla JS, SVG alien, WebAudio voice
tools/                 auto-player, HTTP and browser playthroughs, UI audit, GIF recorder, static build
tests/                 pytest suite (88 tests)
.github/workflows/     CI: test, build, deploy to gh-pages on every push to master
```

<details>
<summary><b>🧬 How the language engine works, in detail</b></summary>

<br>

[`contact/language.py`](contact/language.py) is pure, deterministic Python. A seed produces:

1. **Sounds:** 7–12 consonants and 3–7 vowels, weighted syllable shapes (CV, CVC, V, CVV) and allowed word endings. Some languages come out soft and vowel-heavy (`ka paunau hauraut`); others are harsh (`khumithi xatat`).
2. **Vocabulary:** 120 concepts: objects, actions, qualities, numbers 1–5, pronouns, directions, interjections, and words for questions, negation and tense. Common words get the shortest forms. No two words, plural forms included, can collide.
3. **Grammar:** any of SVO, SOV, VSO, VOS, OVS or OSV; adjectives and numbers before or after the noun; plurals by suffix, prefix or repeating the first syllable; the question word at the start or the end; negation, tense and direction gathered around the verb.

**Seed 42, *Shoumexaat*** (verb–subject–object, plural `-tu`, question word first):

| Alien | Meaning |
|---|---|
| `shia` | Hello. |
| `shi shut thu latu xatat` | I want three red stones. |
| `maitsaat foue she loutse faamat` | You don't touch the blue crystal. |
| `thoutet xaat tat` | The storm will come. |
| `futa xit tat tsusaa` | The storm broke the ship. |
| `louttui xit qut khaxoui` | We left home. |
| `lout xi she` | You go left. |
| `mat tsoufi she si` | Do you see the child? |

</details>

<details>
<summary><b>💓 The alien: four personalities and five emotions</b></summary>

<br>

Each seed draws one of four personalities: **the Luminous Wanderer**, **the Watcher at the Edge**, **the Keeper of Names** and **the Small Storm**, each with its own baseline trust, fear, curiosity and patience ([`contact/alien.py`](contact/alien.py)).

- Being understood raises its trust. Gibberish costs patience, and English costs more. Wrong answers in a crisis frighten it, and an exhausted alien takes mistakes harder.
- Its pupils dilate with fear and it crouches; its fronds flatten or flare; its skin warms toward gold as it trusts you and greys out as its patience runs thin.
- Its voice is synthesised with WebAudio, pitched per vowel, and trembles when it is scared.

**How to play:** 👉 **point** at anything and it names it · 👂 every word you hear goes into your **phrasebook** as `???`, then *hunch*, then **confirmed** · ❓ **guess** what a word means and it nods or shows you · 🗣 **speak** by clicking words or typing with Tab-autocomplete · ↻ ask it to repeat **slower** · 🤫 go quiet and it takes the lead.

</details>

<details>
<summary><b>🌐 How the live site runs with no server</b></summary>

<br>

- [`contact/api.py`](contact/api.py) holds every game route with no web framework. The FastAPI server ([`app.py`](app.py)) and the browser router ([`web.py`](web.py)) both use it, so the website and the server run identical code.
- In the browser, the page calls `web.handle(method, path, body)` instead of `fetch`, and saves go to `localStorage`.
- The first visit downloads Pyodide (over 10 MB) and shows each stage: downloading the engine, starting Python, loading the language, ready. After that the browser caches it. If the CDN is unreachable, the page says so and offers **Retry**; if the download only stalls, it says so after 45 s and offers Retry.
- On every push to `master`, [GitHub Actions](.github/workflows/ci.yml) runs the tests, builds the site with `tools/build_static.py` and publishes it to the `gh-pages` branch.

**Server storage is bounded:** at most 200 games in memory (least recently used out first; an evicted game is rebuilt from its save), and saves on disk are deleted after 7 days untouched or oldest first beyond 5,000. A game touched in the last 30 minutes is never evicted.

</details>

<details>
<summary><b>📱 Phones, keyboards and accessibility</b></summary>

<br>

| Before → after, 375 px | Before → after, 320 px |
|:-:|:-:|
| ![375 px before and after](docs/mobile/375-game.png) | ![320 px before and after](docs/mobile/320-game.png) |

- **Phones:** below 700 px the game becomes one scrolling column. Full games play at 375 px and 320 px with every move a real tap; at every mission the test checks that nothing overflows the screen and that no control is smaller than 24×24 px.
- **Keyboard only:** every action works with Tab, Enter and Space (arrow keys also move you in the Rescue). Focus is always visible and survives the screen re-rendering.
- **Screen readers:** scene objects are named buttons, the alien's lines are a live region, the transcript is a log, the notes are tabs. axe-core reports 0 WCAG 2.2 A/AA violations on the intro, a mission screen (desktop and 375 px) and the ending card.
- **Reduced motion:** with `prefers-reduced-motion`, the starfield is still and no looping animation runs.

</details>

<details>
<summary><b>🔌 API</b></summary>

<br>

| Method | Endpoint | Body |
|---|---|---|
| `POST` | `/api/new` · `/api/load` | `{seed?}` · `{save}` |
| `GET` | `/api/game/{id}` | |
| `POST` | `/api/game/{id}/point` · `/say` · `/guess` | `{obj}` · `{text}` · `{form, meaning}` |
| `POST` | `/api/game/{id}/offer` · `/choose` · `/move` | `{items}` · `{index}` · `{dir}` |
| `POST` | `/api/game/{id}/repeat` · `/idle` | |
| `GET` | `/api/game/{id}/phrasebook` · `/journal` · `/save` · `/lore` | |

Each action returns the alien's new lines (translated only where the player knows the words), new discoveries and the full game state.

</details>

---

## 🔎 Honest limitations

- **First load is heavy.** The live site downloads Pyodide (over 10 MB) on the first visit, then the browser caches it. If the CDN is unreachable or stalls, the page says so and offers Retry — but it cannot conjure the engine offline on a first visit.
- **The language is a world, not a universe.** 120 concepts, numbers 1–5, one clause at a time: no relative clauses or conjunctions yet, so *"the stone that you threw"* is beyond it for now. That constraint is also what makes it learnable in one sitting.
- **Gemini's real service is unverified.** No Gemini API key was available while building this. The request format, response parsing, timeout and 429/500/safety-block fallbacks are verified against a local fake Gemini server over real HTTP; Google's live service is **not** verified. The game is fully playable with no key, and no network call is made without one.
- **Accessibility has edges.** axe-core could not decide contrast for text drawn over gradients or the starfield, so that text was checked by eye. The game was played by an automated player through real browser input, not by people using assistive technology.
- **Proof has a shape.** The 5,000/5,000 round-trip and the 120/120 auto-player sweep prove the engine is exact and the game is completable. They do not prove every human will find every seed equally gentle — some languages are harsher, and that is part of the encounter.

---

## 🗺 What's next

- [ ] Relative clauses and conjunctions (*"the stone that you threw"*)
- [ ] Speech input: say alien words aloud and match them against the language's sounds
- [ ] Dialects: two aliens whose languages share roots but differ in sound changes
- [ ] Linguist mode: reveal the full grammar after the ending and compare it with what you worked out
- [ ] A short trailer with sound

---

## 📄 License

MIT — see [LICENSE](LICENSE). Take the engine, generate your own first contact.

---

<div align="center">

### [▶ Meet your alien](https://abdullah-alam-dev.github.io/first-contact/)

*Somewhere in the seed space there is a language nobody has ever spoken, waiting for its first conversation. It might as well be with you.*

*If it ever gives you a name in its language, keep it.* 🌌

</div>
