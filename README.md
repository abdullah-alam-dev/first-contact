<div align="center">

# 👽 FIRST CONTACT

### An alien is trying to talk to you. Learn its language.

**`mat tse xaat she qut`** — *"Will you remember us?"*<br>
*That is a real sentence, in a real invented language, generated for one player. Yours will be different.*

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![CI and deploy](https://github.com/abdullah-alam-dev/first-contact/actions/workflows/ci.yml/badge.svg)](https://github.com/abdullah-alam-dev/first-contact/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-88%20passing-2ea44f?logo=pytest&logoColor=white)](#-verify-it-yourself)
[![No API key](https://img.shields.io/badge/API%20key-not%20required-8A2BE2)](#-quickstart)
[![Vanilla JS](https://img.shields.io/badge/frontend-vanilla%20JS-F7DF1E?logo=javascript&logoColor=black)](static/index.html)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

| 🗣️ 120-word languages | 🔀 6 word orders | ✅ 5,000-sentence round-trip | 🎯 5 missions | 🌌 4 endings |
|:---:|:---:|:---:|:---:|:---:|
| invented fresh per player | SVO · SOV · VSO · VOS · OVS · OSV | every one parses back exactly | First Words → The Question | fluency × trust |

## [▶ Play it now, in your browser](https://abdullah-alam-dev.github.io/first-contact/)

[**How it runs online**](#-play-online) · [**Quickstart**](#-quickstart) · [**How to play**](#-how-to-play) · [**The language engine**](#-how-the-language-engine-works) · [**API**](#-api)

<br>

<img src="docs/first-contact.gif" alt="Real gameplay, seed 42: first words, a guess landing, the trade, the warning, the ending card" width="90%">

<sub>Real gameplay, recorded from a seed-42 game with <code>tools/record_gif.py</code>: first words, a guess landing, the trade, the warning, the ending.</sub>

</div>

---

## ✨ What is this?

An AI alien has landed. It is curious, emotional and desperate to communicate, but it speaks a language **no human has ever heard, invented fresh for every player**. There is no translator and no dictionary. No walkthrough can help, because your alien's language didn't exist before you opened the game.

You learn it the way a child does. It **points at things and names them**, repeats itself when you're lost, **corrects your grammar** like a parent, gets frustrated, gets delighted. Your phrasebook fills in only with words you have actually discovered.

Five missions depend on real communication: a trade, a warning shouted as the ground shakes, a rescue in the dark. The last one is a question that matters, which you must answer **in its language**. Your fluency and its trust in you decide how the story ends.

<table>
<tr>
<td width="33%" align="center">🧬<br><b>Procedural languages</b><br><sub>Sounds, a 120-word vocabulary and grammar built from a seed. Every sentence parses back exactly.</sub></td>
<td width="33%" align="center">💓<br><b>An alien with feelings</b><br><sub>Four personalities. Trust, fear, curiosity, patience and joy show in its skin, eyes, posture and voice.</sub></td>
<td width="33%" align="center">📖<br><b>Learn by discovery</b><br><sub>Words move from <code>???</code> to <i>hunch</i> to <b>confirmed</b>. Translations fade in as you learn.</sub></td>
</tr>
<tr>
<td align="center">🎯<br><b>Five missions</b><br><sub>Trade, survive a warning, guide a rescue, answer the question that matters.</sub></td>
<td align="center">🔌<br><b>Runs with no API key</b><br><sub>Fully deterministic and offline. Gemini is optional, for flavour text only.</sub></td>
<td align="center">🧪<br><b>Tested end to end</b><br><sub>88 tests, plus an auto-player that finishes every mission in real Chrome: desktop, phone and keyboard-only.</sub></td>
</tr>
</table>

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

<div align="center">
<img src="docs/first-words.png" alt="First words: pointing at objects to learn their names" width="90%">
</div>

| 🤝 The Trade | ⚠️ The Warning | 🧭 The Rescue |
|:---:|:---:|:---:|
| ![The Trade](docs/trade.png) | ![The Warning](docs/warning.png) | ![The Rescue](docs/rescue.png) |

<div align="center">

**The ending**, with a downloadable result card for your language.<br>
<img src="docs/ending.png" alt="Ending screen and shareable result card" width="90%">

</div>

---

## ▶ Play online

**Live: [https://abdullah-alam-dev.github.io/first-contact/](https://abdullah-alam-dev.github.io/first-contact/)** (free, no sign-up, nothing to install)

The live site is a static GitHub Pages build. The real Python engine runs inside your browser through [Pyodide](https://pyodide.org) (Python compiled to WebAssembly), so there is no server at all:

- `contact/api.py` holds every game route, with no web framework. The FastAPI server (`app.py`) and the browser router (`web.py`) both use it.
- In the browser, the page calls `web.handle(method, path, body)` instead of `fetch`, and saves go to `localStorage`.
- The first visit downloads Pyodide (over 10 MB) before *Make contact* lights up, with progress shown in stages (downloading the engine, starting Python, loading the language, ready). After that the browser caches it.
- If the CDN is unreachable, the page says so and offers **Retry** instead of hanging. If the download only stalls (no error), it says "taking longer than usual" after 45 s and offers Retry, and gives up with an error after 4 minutes.
- **Deployment is automatic.** On every push to `master`, [GitHub Actions](.github/workflows/ci.yml) runs the test suite, builds the site with `tools/build_static.py`, and publishes it to the `gh-pages` branch, which Pages serves. The page's `PY_VER` (a hash of the shipped Python files) changes with each build.

Build and preview the static site yourself:

```bash
python -m tools.build_static dist        # index.html + web.py + contact/*.py
python -m http.server -d dist 8765       # open http://localhost:8765
```

Verify any deployment by playing a full game in Chrome (fails on any console, page or network error):

```bash
pip install playwright
python -m tools.live_playthrough https://abdullah-alam-dev.github.io/first-contact/ --seed 42
```

## 📱 Phones, keyboards and accessibility

| Before → after, 375 px | Before → after, 320 px |
|:-:|:-:|
| ![375 px before and after](docs/mobile/375-game.png) | ![320 px before and after](docs/mobile/320-game.png) |
| ![375 px ending before and after](docs/mobile/375-ending.png) | ![320 px ending before and after](docs/mobile/320-ending.png) |

- **Phones:** below 700 px the game becomes one scrolling column: scene, mission, transcript and input, then the phrasebook. Full games play at **375 px and 320 px** wide with every move a real tap; at every mission the test checks that nothing overflows the screen and that no visible control is smaller than 24×24 px.
- **Keyboard only:** every action works with Tab, Shift+Tab, Enter and Space (arrow keys also move you in the Rescue). Focus is always visible, survives the screen re-rendering, moves to the scene when the game starts and to the result card at the end. A full game has been played with the keyboard alone, no mouse.
- **Screen readers:** scene objects are named buttons ("Point at the red stones"), the alien's lines are a live region, the transcript is a log, the notes are tabs. [axe-core](https://github.com/dequelabs/axe-core) reports **0 WCAG 2.2 A/AA violations** on the intro, a mission screen (desktop and 375 px) and the ending card.
- **Reduced motion:** with `prefers-reduced-motion`, the starfield is still, the typewriter and fade-ins are skipped, and no looping animation runs.

```bash
uvicorn app:app --port 8000 &
python -m tools.live_playthrough http://127.0.0.1:8000/ --width 375 --height 740   # phone
python -m tools.live_playthrough http://127.0.0.1:8000/ --width 320 --height 568   # small phone
python -m tools.live_playthrough http://127.0.0.1:8000/ --keyboard                 # no mouse
python -m tools.ui_audit http://127.0.0.1:8000/       # axe-core, reduced motion, blocked-CDN recovery
```

Honest limits: axe could not decide contrast for text drawn over gradients or the starfield (it reports those as "incomplete", not failed), so that text was checked only by eye. The game was played by an automated player through real browser input, not by people using assistive technology.

---

## 🚀 Quickstart

```bash
git clone https://github.com/abdullah-alam-dev/first-contact.git
cd first-contact
pip install -r requirements.txt
uvicorn app:app
```

Then open **http://localhost:8000**.

This needs Python 3.11+. There's no API key, no database and no build step.

| Want to… | Do this |
|---|---|
| Play a specific language | Type a seed on the title screen, or open `http://localhost:8000/?seed=42` |
| Get a brand-new language | Leave the seed blank |
| Add AI-written flavour text | Set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`, default `gemini-2.5-flash`) |

> **Gemini never speaks for the alien.** It only writes the English dossier *about* the alien. Every alien word comes from the local, deterministic language engine. Without a key, a local dossier is used instead.

**What is verified, and how.** No Gemini API key was available while building this, so:

| Part | Verified against |
|---|---|
| Game fully playable with no key; no network call at all without one | Real runs (every test and playthrough runs keyless) |
| Request format: URL, model override, key in the `x-goog-api-key` header (never the URL), prompt forbids alien words | A local fake Gemini server, over real HTTP (`tests/test_gemini.py`) |
| Response parsing and clean-up (markdown stripped, 700-character cap) | The fake server returning a response in Gemini's documented `generateContent` format (`tests/fixtures/`, hand-written, not recorded from Google) |
| Timeout, HTTP 429/500, safety-blocked, empty and malformed replies all fall back to the local dossier | The fake server misbehaving; the timeout is a real socket timeout |
| Google's real service | **Not verified.** Set `GEMINI_API_KEY` and open a new game to try it; the dossier's `source` is `gemini` when it worked |

---

## 🕹 How to play

| Action | What happens |
|---|---|
| **👉 Point** | Click anything in the scene. The alien names it. Point again and it describes it (*"red stone"*), then counts it (*"three red stones"*), then acts out a verb with it. |
| **👂 Listen** | Every word you hear goes into your **phrasebook** as `???`. Context such as a gesture or its skin flushing makes it a *hunch* (`red?`). When there's no doubt left, it's **confirmed**. |
| **❓ Guess** | Click *guess* on any word and say what you think it means. The alien nods, or shakes its head and shows you the real meaning. |
| **🗣 Speak** | Build sentences from the word bank, or type with Tab-autocomplete. Get the word order wrong and it still understands you, then says it back correctly, the way a parent would. |
| **↻ Slower** | Ask it to repeat itself syllable by syllable. This costs a little of its patience. |
| **🤫 Wait** | Go quiet and it takes the lead: it points at something and teaches you. |

Translations appear **only for words you've actually learned**, including in older lines of the conversation. You can watch your understanding of earlier exchanges grow.

### The five missions

| # | Mission | What it tests |
|:-:|---|---|
| 1 | **First Words** | Return its greeting, learn names by pointing, answer *"what is this?"* three times. |
| 2 | **The Trade** | **Comprehension:** it asks for exact items (*"two gold fruits"*) and you hand them over from your satchel. **Production:** ask for one of its treasures, in its language. |
| 3 | **The Warning** | **Comprehension under pressure.** The ground shakes and it shouts a warning. The answer choices differ in exactly what you must decode: negation, colour, verb, direction. |
| 4 | **The Rescue** | Follow its directions down a canyon, then *give* directions in its language to guide it, blind, to its trapped child. |
| 5 | **The Question** | It asks something that matters (*"Will you remember us?"*). Answer in a full sentence, in its words. Yes or no, but mean it. |

### Four endings

| Ending | How you get there |
|---|---|
| 🌌 **Kinship** | Fluent *and* trusted, and you said yes to its question. It gives you a name in its own language. |
| 🏛 **The Envoy** | Fluent, but without that bond. |
| 🤲 **Friends Without Words** | Trusted, but the language never fully came. |
| 📡 **Static** | Neither. |

Fluency combines confirmed vocabulary, words you used correctly, how accurately you speak, and first-try comprehension. It's graded **S / A / B / C / D**.

---

## 🧬 How the language engine works

This is not fake alien-speak. [`contact/language.py`](contact/language.py) is a real computational-linguistics engine in pure, deterministic Python. A seed produces:

1. **Sounds:** 7–12 consonants and 3–7 vowels, weighted syllable shapes (CV, CVC, V, CVV) and allowed word endings. Some languages come out soft and vowel-heavy (`ka paunau hauraut`); others are harsh (`khumithi xatat`).
2. **Vocabulary:** 120 concepts: objects, actions, qualities, numbers 1–5, pronouns, directions, interjections, and words for questions, negation and tense. Common words get the shortest forms. No two words, plural forms included, can collide.
3. **Grammar:**
   - word order: any of SVO, SOV, VSO, VOS, OVS, OSV
   - adjectives and numbers placed before or after the noun
   - plurals made by suffix, prefix or repeating the first syllable
   - the question word placed at the start or the end
   - how negation, tense and direction gather around the verb

Meanings are structured objects:

```python
Meaning(subj=NP("you"), verb="remember", obj=NP("we"), tense="future", q=True)
```

`realize(meaning)` turns a meaning into an alien sentence, and `parse(sentence)` recovers the meaning. **For every well-formed meaning, `parse(realize(m)) == m`.** The tests check this on 5,000 random sentences across ten seeds.

The parser also forgives learners. Given wrong word order or a missing subject, it works out what you meant and returns the corrected sentence, which the alien says back to you.

### A taste: seed 42, the *Shoumexaat* language

Word order is verb–subject–object, plurals add `-tu`, and questions start with a question word.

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
| `mat tse xaat she qut` | Will you remember us? |
| `tse xaat shut she` | I will remember you. |

Seed 2026 says that last sentence as `au hauraut na khat`. To print any language, run `python -m tools.sample <seed>`.

---

## 💓 The alien

[`contact/alien.py`](contact/alien.py): each seed draws one of four personalities: **the Luminous Wanderer**, **the Watcher at the Edge**, **the Keeper of Names** and **the Small Storm**. Each has its own baseline trust, fear, curiosity and patience, and its own temperament.

How it reacts to you:
- Being understood raises its trust.
- Gibberish costs patience, and English costs more.
- Wrong answers in a crisis frighten it.
- When its patience is exhausted, it takes mistakes harder.

How it shows its feelings in the browser:
- Its pupils dilate with fear, and it crouches when afraid.
- Its fronds flatten or flare.
- Its skin warms toward gold as it trusts you and greys out as its patience runs thin.
- Its voice, synthesised with WebAudio and pitched per vowel, trembles when it's scared.

---

## 🏗 Architecture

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

**Saves can't drift out of sync.** A save is just `{seed, actions}`. Loading replays the actions against the deterministic engine, and games survive a server restart.

**Server storage is bounded.** At most 200 games are kept in memory, least recently used first out; an evicted game is rebuilt from its save on its next request. Saves on disk are deleted after 7 days untouched, or oldest first beyond 5,000. A game touched in the last 30 minutes is never evicted from either. (`contact/storage.py`, `tests/test_storage.py`)

---

## 🔌 API

All endpoints use JSON. Each action returns:
- the alien's new lines, with translations only for words the player knows
- new discoveries
- the full game state

| Method | Endpoint | Body |
|---|---|---|
| `POST` | `/api/new` | `{seed?}` |
| `POST` | `/api/load` | `{save}` |
| `GET` | `/api/game/{id}` | |
| `POST` | `/api/game/{id}/point` | `{obj}` |
| `POST` | `/api/game/{id}/say` | `{text}` |
| `POST` | `/api/game/{id}/guess` | `{form, meaning}` |
| `POST` | `/api/game/{id}/repeat` · `/idle` | |
| `POST` | `/api/game/{id}/offer` | `{items}` |
| `POST` | `/api/game/{id}/choose` | `{index}` |
| `POST` | `/api/game/{id}/move` | `{dir}` |
| `GET` | `/api/game/{id}/phrasebook` · `/journal` · `/save` · `/lore` | |

---

## 🧪 Verify it yourself

```bash
pytest                                        # 88 tests
python -m tools.autoplay 42 2026 --verbose    # a fair learner plays every mission headlessly
python -m tools.autoplay 42 --skill 0.35      # ...or a careless one (watch the ending change)
uvicorn app:app --port 8000 &
python -m tools.api_playthrough 42 2026       # full games over HTTP, checked step by step
```

The auto-player is a **fair learner**: it only understands words its phrasebook has revealed, and only uses grammar once it has worked out the word order.

| Seed | Language | 10th word confirmed | First-try comprehension | Ending |
|:-:|---|:-:|:-:|---|
| 42 | Shoumexaat | action 8 | 7 / 10 | 🌌 Kinship, fluency 76 (B), trust 100 |
| 2026 | Tiniyaa | action 8 | 7 / 10 | 🌌 Kinship, fluency 75 (B), trust 92 |
| 7 | Mavooxook | action 8 | 5 / 9 | 🌌 Kinship, fluency 73 (B), trust 100 |

A careless learner (35% care) lands on *The Envoy* or *Static*. In a sweep of 120 automated games (60 seeds, careful and careless), every game reached an ending.

---

## 🗺 Roadmap

- [x] Recorded gameplay GIF
- [ ] A short trailer with sound
- [ ] Relative clauses and conjunctions (*"the stone that you threw"*)
- [ ] Speech input: say alien words aloud and match them against the language's sounds
- [ ] Dialects: two aliens whose languages share roots but differ in sound changes
- [ ] Linguist mode: reveal the full grammar after the ending and compare it with what you worked out
- [x] Mobile layout

---

<div align="center">

**MIT licensed.** See [LICENSE](LICENSE).

*If the alien ever gives you a name in its language, keep it.* 🌌

</div>
