---
name: build
description: Builds a presentation from its deck.json into an offline HTML deck and proves it - draws the diagrams, places footage, runs the browser checks at three screen sizes (layout, offline, keys, timing, clips, the presenter window), reviews the contact sheets, and applies the owner's redlines until the deck is theirs. Use when the owner says "build the deck", "make the slides", "show me the presentation", sends changes to a deck ("make the heading shorter", "swap slides 3 and 4", "the diagram should show…"), wants a slide added, or a check has failed.
argument-hint: "[deck folder] [redlines]"
---

# Build the deck and prove it

The deck is `deck.json`. A tool builds it into `dist/`, a folder that opens from `index.html` with no server and
no internet; another tool opens that folder in a real browser and measures every slide. This skill runs the two
until the deck is clean, looks at it, and then changes it with the owner.

```
deck.json + assets/ + the brand  --build-->  dist/      (replaced on every build; never edited by hand)
dist/                            --check-->  review/    sheets of every slide at three sizes, and check.json
```

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Quote every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## Who does what

| Step | Tier |
|---|---|
| 1. Drawing the diagrams from their descriptions | bulk (`diagrams.md`); design says what each stage shows |
| 2. Build and check until clean | bulk (`checks.md`) |
| 3. Looking at the sheets | design, yourself, always |
| 4. Showing the owner | design |
| 5. Redlines: a changed word, order, a swap | design decides; bulk rebuilds. A handful of edits: do them yourself |

Hand steps 1 and 2 to the `builder` agent in one brief: the deck folder, `diagrams.md` and `checks.md` by
path, and "stop when `check.py all` passes or after three tries at the same finding".
Rules: `../../delegation.md`.

## Before starting

```sh
python "$P"/deck.py show          # the profile and brand, once a session
```

Read the deck's `README.md` (its state and decisions) and `outline.md`. If there is no approved outline, the
`outline` skill comes first: a deck built before its story is settled is built twice.

## Steps

### 1. Diagrams

A `story` slide, and any `visual`, takes either a generator spec (flow, layers, hub, timeline: nothing to
draw) or an SVG file. For each SVG the outline describes, draw it as `diagrams.md` says: in the deck's own
classes, so that it takes the brand's colours and type, with every part marked with the stage it belongs to.

The description says what each stage must show. If it does not, that is a question for the design tier, not
something to settle while drawing.

### 2. Build, check, fix

```sh
python "$P"/deck.py build "<deck>"
python "$P"/check.py all "<deck>/dist" --out "<deck>/review"
```

`checks.md` explains every line these print and what to do about each. In short:

- `PROBLEM` from the build: a field or file is missing. Fix `deck.json`.
- `WARN` from the build: text over its budget, alt text missing, a stand-in still in place.
- `PROBLEM` from the check: something does not fit, cannot be read, asks for the web or does not behave.
- The deck is clean when `check.py all` ends with `all checks passed`.

What may be changed to make something fit, without asking: where a line breaks (`\n`); a diagram's geometry;
an `aspect`; `flip`. What may not: any word. Text that does not fit goes back to whoever writes the words, with
the slide, the field and by how much.

### 3. Look at it

Open the sheets yourself: `review/sheet-1920-1.jpg`, `sheet-1366-1.jpg`, `sheet-390-1.jpg` (and `-2`, `-3` for
a long deck). The tools measure; they do not see. Look for:

- a slide that is correct and dull: three slides in a row with the same layout, a wall of text;
- headings that break badly (one word alone on the last line);
- a diagram whose finished state is not self-explanatory, or whose accent is on the wrong part;
- footage whose important part is too small to read from the back of a room;
- a stand-in that is still there;
- anything that does not look like the brand's specimen.

Fix what is wrong, rebuild, and check the slide you changed:

```sh
python "$P"/check.py shots "<deck>/dist" --out "<deck>/review" --only <slide id>
```

For motion, open `dist/index.html` in a browser, or trust `check.py runtime`, which times the builds and clips
against the brand's settings. `motion.md` says how the deck behaves and why.

### 4. Show the owner

Give them the path to `dist/index.html` and how to drive it: Up and Down change slide, Left and Right move
within one (or the clicker mapping, if the brand uses it); **N** or the Presenter button opens the notes
window; the button beside it goes full screen. `dist/README.txt` says the same for whoever receives the deck. Show the 1920 sheet in the conversation. Say what is still a stand-in and what you would look at first.

Ask for redlines in whatever form is easy: slide by slide, or all at once.

### 5. Redlines

Each redline is a change to `deck.json` (or to a diagram, or to the brand), then a build and a check of that
slide. Sort them first:

| The redline… | Goes to |
|---|---|
| changes words, order, emphasis, a layout | `deck.json`; design writes the words |
| changes what the talk argues, adds or removes a section | the `outline` skill, then back here |
| changes a colour, a typeface, the pace of every build | the brand file, then the `brand` skill's specimen; it changes every deck |
| asks for footage that does not exist | the `footage` skill |
| "this feels slow" on one slide | `timing` at the top of this deck's `deck.json`, not the brand |

Record each decision of the owner's in the deck's `README.md` with the date. When a redline states a standing
preference ("never put more than three bullets on a slide"), record it under `notes` in the profile or the
brand, so the next deck starts with it.

After the last redline, run the whole check again, not only the changed slide:

```sh
python "$P"/check.py all "<deck>/dist" --out "<deck>/review"
```

### 6. Finish

Update the deck's `README.md`: state, what is real, illustrative and planned (now that the media is in), the
check's numbers, and what remains. The `export` skill makes what gets handed over.

`lessons.md` beside this file lists what has gone wrong in real decks and how each was caught. Read it before
the first build of a deck that has footage or a hand-drawn diagram.
