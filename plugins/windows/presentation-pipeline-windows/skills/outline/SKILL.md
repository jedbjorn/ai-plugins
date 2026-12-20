---
name: outline
description: Turns what the owner has - a brief, notes, a document, a product, a rough idea said aloud - into the story of a presentation and then into deck.json, the deck as data. Establishes the audience, the decision wanted, the length and the setting; separates what is real from what is illustrative or planned; maps the story to slides, diagram stages, clips and speaker notes; and gets the owner's approval of the outline before anything is built. Use when the owner wants to start a presentation, says "outline", "storyboard", "plan the deck", "turn this document into a deck", hands over source material for a talk, or wants to restructure an existing deck's story.
argument-hint: "[deck folder] [source files or links]"
---

# From a brief to the deck as data

A deck fails at the story far more often than at the slide. This skill settles the story with the owner in
words, where a change costs a sentence, and then writes it as `deck.json`, which the `build` skill turns into
slides. Nothing is built here.

```
brief.md      who it is for, what they should do afterwards, how long, where, what must and must not appear
outline.md    one block per slide: takeaway, what is on screen, layout, what is said aloud, minutes
deck.json     the same, as data: the fields of each layout are in layouts.md beside this file
```

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Quote every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## Before starting

```sh
python "$P"/deck.py show          # the profile and brand; if it says there is none, run the setup skill first
python "$P"/deck.py new <slug> --title "…"     # if the deck's folder does not exist yet
```

Read the brand's `voice` and `style`, the profile's `evidence` rule and `privacy` lists. They bind every word
written here.

## Who does what

| Step | Tier |
|---|---|
| 1 to 5. The brief, the reading, the story, the outline, the review | design, with the owner |
| 6. Writing `deck.json` from the approved outline | design (the words are the work) |
| 7. The first build to see that it fits | bulk, or yourself: it is two commands |

All of this is design work: do it in the conversation if you are the design tier, otherwise hand steps 2 to 6
to an agent of that tier with the deck folder and this file. `../../delegation.md`.

## Steps

### 1. The brief

Open `<deck>/brief.md`. Fill it from what the owner already said and from the profile; ask only for what is
missing and matters, in one round:

- **Audience**: who is in the room, what they already know, what they are sceptical of.
- **Afterwards**: the one decision or action. A deck with no answer here is a report; say so and ask again.
- **Length**: minutes of talking. Questions inside or after.
- **Setting**: presented live; sent to be read alone; recorded. A read-alone deck needs more words on the
  slide; a live one needs fewer and good notes; a recording needs timing.
- **Must and must not**: demonstrations to include, figures, credits; what is confidential or not yet true.
- **Outputs**: from the profile's `delivery.outputs`, unless this deck differs.

If the owner supplies an outline of their own, it is the starting point: keep its order and wording, and raise
what you would change as questions.

### 2. Read the material, once

Read every source in full, one time. Then write under "What is real, what is illustrative, what is planned"
in the brief each claim the deck could make, in one of the three lists. This is the evidence rule made
concrete, and the owner confirms it in step 5:

- **real**: it exists and can be shown or cited;
- **illustrative**: a concept drawing, an example with made-up data, a typical case;
- **planned**: not true yet.

A claim that fits none of them does not go in the deck.

### 3. The story

Find the one sentence the audience should repeat afterwards, and the order of ideas that makes it inevitable.
Write it as a list of takeaways, one line each, before thinking about slides. Guides, not rules:

- one idea per slide; an idea that needs two sentences to state is two slides or a diagram;
- about one slide per one to two minutes of talking; fewer when there is footage or a build;
- start with why this audience should care, not with who the presenter is;
- show before telling: the demonstration comes before the explanation of how it works;
- end on what happens next, with the contact.

### 4. The outline

Write `<deck>/outline.md`: one block per slide with its takeaway, what is on screen, the layout, what is said
aloud and its minutes. Choose each layout by what carries the idea (`layouts.md` has the full list):

| The idea is… | Layout |
|---|---|
| the opening | `title` |
| a claim and its reasons | `points` |
| a process, a structure, a sequence, a before and after | `story` (a diagram that builds in stages) |
| one idea that needs a sentence and a shape | `split` |
| the product doing something | `media` (one clip, or tabs of clips of the same kind) |
| several examples, one at a time, each with its caption | `gallery` |
| someone else's words | `quote` |
| a few figures | `numbers` |
| a new chapter | `section` |
| the ask | `closing` |

For every `story` slide, write what each stage adds, in order: that list is the diagram's specification.
For every `media` and `gallery` slide, name the footage: what it must show to support the claim, whether it
exists, and its shape (wide screen or tall). Footage that does not exist yet is the `footage` skill's work;
until then the slide carries a stand-in that says what is coming.

Put what the presenter adds under "Said aloud". Slides are not a transcript: if a sentence is said, it does
not also need to be read.

Add the minutes and compare the total with the brief's length.

### 5. Review with the owner

Show the outline as a numbered list of takeaways with layouts and minutes, the three lists of claims, and
your open questions. This is the cheapest moment to change anything: say so, and ask what is missing, what is
too long and what they would never say. Revise until they approve the story. Record the approval and the date
in the deck's `README.md`.

### 6. Write deck.json

Write `<deck>/deck.json` from the approved outline, using the fields in `layouts.md`. Rules for the words:

- **Headings** say the takeaway, not the topic: "Meetings turn into tasks by themselves", not "Meeting
  features". Mark the turn of the heading with `*emphasis*`; break lines with `\n` where a person would breathe.
- **Stay inside the budgets** in `layouts.md`. They are what fits at the size a room can read. When an idea
  does not fit, the slide has two ideas.
- **The brand's voice**: its `tone` and `say`; none of its `avoid`.
- **Notes** (`notes`, a list of paragraphs) are what the presenter says: full sentences, in their voice, with
  the turn to the next slide. When the profile says they speak from notes, every slide has them.
- **Alt text** for every diagram, picture and clip: one sentence saying what it shows.
- **Every figure** names its source on the slide (`source`), or says it is illustrative.
- **Nothing on the profile's `privacy.never_show` list** appears in any field, note or file name.
- `minutes` on every slide; `id` short, lower-case, stable (it is the slide's address: `index.html#id`).

Describe each diagram: a generator spec for a flow, layers, hub or timeline; or, for a drawing of its own, the
path of an SVG to be drawn (`assets/diagrams/<name>.svg`) with the list of stages from the outline. The `build`
skill draws it.

### 7. See that it fits

```sh
python "$P"/deck.py build "<deck>"
```

`PROBLEM` lines stop the build (a missing field, a file that is not there). `WARN` lines name text over its
budget, missing alt text and stand-ins still in place. Fix the words that run over, here, now: shortening is
writing. Leave stand-in warnings for the `footage` skill.

Update the deck's `README.md` (state, decisions, the three lists) and hand over to the `build` skill.
