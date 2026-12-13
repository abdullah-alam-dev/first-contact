<div align="center">

# 👽 FIRST CONTACT

### *An alien is trying to talk to you. Learn its language.*

**`mat tse xaat she qut`** — *"Will you remember us?"*
*That is a real sentence, in a real invented language, generated for one player. Yours will be different.*

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-67%20passing-brightgreen)](#verifying-it-yourself)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![No API key](https://img.shields.io/badge/API%20key-not%20required-blue)](#quickstart)

| 🗣️ 120-word languages | 🔀 6 word orders | ✅ 2,000-sentence round-trip | 🎯 5 missions | 🌌 4 endings |
|:---:|:---:|:---:|:---:|:---:|
| invented fresh per player | SVO · SOV · VSO · VOS · OVS · OSV | verified perfect | First Words → The Question | fluency × trust |

</div>

An AI alien has landed. It is curious, emotional and desperate to communicate — but it speaks a language **no human has ever heard, invented fresh for every player**. There is no translator. No dictionary. No walkthrough can save you, because your alien's language has never existed before you opened the game.

You learn the way a child does. It points at things and names them. It repeats itself when you're lost, corrects your grammar like a parent, gets frustrated, gets delighted. Your phrasebook fills in only with words you have actually discovered. Five missions depend on real communication — a trade, a warning shouted as the ground shakes, a rescue in the dark — ending with a question that matters, which you must answer **in its language**.

![First words: pointing at objects to learn their names](docs/first-words.png)

## Your first 60 seconds

> It raises a hand. **`shia.`**
>
> You point at a green crystal. It names it, slowly: **`faamat`** — *crystal*. The word lands in your phrasebook, confirmed.
>
> You point at the water. **`taakhaakhou.`** At the fire. **`khumithi.`**
>
> Then it looks at you and asks something: **`mat lie laa`** — *(question)? it? what?* — hunches, not certainties. It is asking *you* what something is called.
>
> You answer with a word you learned ninety seconds ago. It understands. Its skin warms toward gold.

That exchange is real gameplay from seed 42. On your seed, every word is different.

| The Trade | The Warning | The Rescue |
|---|---|---|
| ![trade](docs/trade.png) | ![warning](docs/warning.png) | ![rescue](docs/rescue.png) |

![Ending and shareable result card](docs/ending.png)

---

## Quickstart

```bash
pip install -r requirements.txt
uvicorn app:app
# open http://localhost:8000
```

Python 3.11+. **No API key, no database, no build step.** Type a seed on the title screen to get a specific language (`?seed=42` works too); leave it blank for a new one.

Optional: set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`, default `gemini-2.5-flash`) to have Gemini write the alien's opening dossier. Gemini writes **only** English flavour text *about* the alien. It never speaks for the alien and never produces a word of the invented language. Without a key, a deterministic local dossier is used.

## How to play

- **Point.** Click anything in the scene. The alien names it. Point again and it describes it ("red stone"), then counts it ("three red stones"), then tells you something about it, acting out the verb.
- **Listen.** Every alien word goes into your **phrasebook** the moment you hear it, as `???`. When context makes a meaning likely (a gesture, its skin flushing red) it becomes a *hunch* (`red?`). When it's unmistakable (you pointed at it, or you saw the same gesture twice) it is **confirmed**.
- **Guess.** Click *guess* on any word and act out what you think it means. The alien nods (confirmed) or shakes its head and demonstrates the real meaning.
- **Speak.** Click words in the phrasebook or the word bank to build a sentence, or type with Tab-autocomplete from the words you've discovered. If your word order is wrong, the alien understands you anyway, then repeats the sentence back the right way, like a parent would.
- **↻ slower.** Ask it to repeat itself, syllable by syllable. It costs a little patience.
- Go quiet and it takes the initiative: it points at something and teaches you.

Translations fade in under the alien's words **only** for words you have actually learned, including old lines in the transcript, so you can watch your understanding of earlier conversations grow.

## The five missions

| # | Mission | What it tests |
|---|---|---|
| 1 | **First Words** | Return its greeting, learn names by pointing, answer *"what is this?"* three times. |
| 2 | **The Trade** | *Comprehension.* It asks for exact items ("two gold fruits"); you give exactly that from your satchel. Then *production*: ask for one of its treasures, in its language. |
| 3 | **The Warning** | *Comprehension under pressure.* The ground shakes and it shouts a warning. The choices differ in exactly the features you must decode: negation, colour, verb, direction. |
| 4 | **The Rescue** | Follow its directions down a canyon, then *give* directions in its language to guide it, blind, to its trapped child. |
| 5 | **The Question** | It asks something that matters ("Will you remember us?"). Answer with a full sentence, in its words. Yes or no, but mean it. |

**Endings** come from fluency (vocabulary, how accurately you speak, and whether you understood on the first try) and trust (the alien's feelings toward you):
*Kinship* (it gives you a name in its tongue) · *The Envoy* · *Friends Without Words* · *Static*. Grades run S/A/B/C/D, and you can download a result card PNG.

## How the language engine works

This is not fake alien-speak. `contact/language.py` is a genuine computational-linguistics engine — pure, deterministic Python. A seed gives you:

1. **Phonology:** a random subset of 7–12 consonants and 3–7 vowels, syllable shapes (CV, CVC, V, CVV) with seeded weights, and allowed codas. Some languages come out soft and vowel-heavy (`ka paunau hauraut`); others are harsh (`khumithi xatat`).
2. **Vocabulary:** 120 concepts (objects, actions, qualities, numbers 1–5, pronouns, directions, interjections, and question/negation/past/future particles), each given a unique form built from that phonology. Short words go to frequent categories. Forms are checked so that no word, and no plural form, collides with another.
3. **Grammar:** word order (any of SVO/SOV/VSO/VOS/OVS/OSV), adjective and number placement (before or after the noun), plural morphology (suffix, prefix or reduplication of the first syllable), question particle position (start or end), and how negation, tense and direction cluster around the verb.

Meanings are structured objects: `Meaning(subj=NP("you"), verb="remember", obj=NP("we"), tense="future", q=True)`.
`realize(meaning)` produces the alien sentence, and `parse(sentence)` recovers the meaning. **For every well-formed meaning, `parse(realize(m)) == m`** — verified on thousands of random sentences across seeds.

The parser is also *lenient*: given a learner's sentence with the wrong word order or a missing subject, it works out the intent (personal pronouns are usually subjects, bare commands mean "you…") and returns the canonical correction, which the alien then says back to you.

Seed 42, the **Shoumexaat** language (VSO, plural suffix `-tu`, question particle first):

| Alien | Meaning |
|---|---|
| `shia` | Hello. |
| `shi shut thu latu xatat` | I want three red stones. |
| `maitsaat foue she loutse faamat` | You don't touch the blue crystal. |
| `thoutet xaat tat` | The storm will come. |
| `futa xit tat tsusaa` | The storm broke the ship. |
| `lout xi she` | You go left. |
| `mat tsoufi she si` | Do you see the child? |
| `mat tse xaat she qut` | Will you remember us? |
| `tse xaat shut she` | I will remember you. |

Seed 2026 renders the same last sentence as `au hauraut na khat`. Run `python -m tools.sample <seed>` to print any language.

## The alien

`contact/alien.py`: each seed draws one of four personalities (the Luminous Wanderer, the Watcher at the Edge, the Keeper of Names, the Small Storm), with its own baseline trust, fear, curiosity and patience, and its own warmth and nervousness multipliers. Its emotions react to you. Being understood raises trust, gibberish costs patience, English costs more, and wrong answers in a crisis frighten it. An exhausted alien takes mistakes harder. In the browser its pupils dilate with fear, it crouches, its fronds flatten or flare, its skin warms toward gold as trust grows and greys out when its patience runs thin, and its voice (WebAudio, pitched per vowel) trembles when it's afraid.

## Architecture

```mermaid
flowchart LR
    B["Browser<br/>one static page · SVG alien · WebAudio voice"] -->|JSON| A["FastAPI<br/>app.py"]
    A --> G["Game orchestrator<br/>contact/game.py"]
    G --> L["Language engine<br/>phonology · grammar · realize/parse"]
    G --> AL["Alien agent<br/>personality · emotions · teaching"]
    G --> M["Missions<br/>First Words → The Question"]
    G --> P["Phrasebook<br/>heard → hunch → confirmed"]
    A -.->|optional, flavour only| GM["Gemini<br/>English dossier text"]
```

```
app.py                 FastAPI: game lifecycle + action endpoints, JSON autosaves
contact/language.py    phonology, lexicon, grammar, realize/parse, English glosses
contact/alien.py       personality, emotions, narration, speech
contact/phrasebook.py  discovery (heard → hunch → confirmed), guesses, grammar breakthroughs, journal
contact/missions.py    the five missions
contact/game.py        orchestrator: scene, actions, scoring, endings, replayable saves
contact/lore.py        local dossier + optional Gemini flavour text
static/index.html      the whole frontend: HTML/CSS/vanilla JS, SVG alien, WebAudio voice
tools/                 headless auto-player, live-server playthrough, language sampler
tests/                 pytest suite (67 tests)
render.yaml            one-click free deploy on Render
```

A save is just `{seed, actions}`. Loading replays the actions against the deterministic engine, so saves can never drift out of sync. Games survive a server restart.

**API** (all JSON): `POST /api/new {seed?}` · `GET /api/game/{id}` · `POST /api/game/{id}/point {obj}` · `…/say {text}` · `…/guess {form, meaning}` · `…/repeat` · `…/idle` · `…/offer {items}` · `…/choose {index}` · `…/move {dir}` · `GET …/phrasebook` · `…/journal` · `…/save` · `…/lore` · `POST /api/load {save}`.
Each action returns the alien's new lines (masked: you only see glosses for words you know), new discoveries, and the full state.

## Verifying it yourself

```bash
pytest                                        # 67 tests
python -m tools.autoplay 42 2026 --verbose    # a fair learner plays every mission headlessly
python -m tools.autoplay 42 --skill 0.35      # ...or a careless one (watch the ending change)
uvicorn app:app --port 8000 &
python -m tools.api_playthrough 42 2026       # full games over HTTP, checked step by step
```

The auto-player is a *fair learner*. It only decodes sentences whose words its phrasebook has revealed, and it only uses grammar once it has noticed the word order. On seeds 42, 2026 and 7 it confirms 10 words by its 8th action (about 72 seconds at a deliberately slow 9 s per action) and completes all five missions.

## Roadmap

- Recorded GIF and a short trailer.
- Relative clauses and conjunctions ("the stone that you threw"), plus a second tense system with aspect.
- Speech input: say the alien words aloud and match them against the phonology.
- Dialects: two aliens from one seed whose languages share roots but differ in sound changes.
- A "linguist mode" that shows the full grammar after the ending, so you can compare it with what you inferred.
- Localised UI (the alien language is already language-neutral).

## Contributing

Issues and pull requests are welcome. The bar: the language must stay real
(`parse(realize(m)) == m` for every well-formed meaning), the game must stay
playable with no API key, and every claim in this README must come from an
actual run. Run `pytest` and `python -m tools.autoplay 42` before submitting.

## License

MIT. See [LICENSE](LICENSE).

<div align="center">

*It understood you, and it chose you. Before it leaves, it gives you a name in its own tongue.*

</div>
