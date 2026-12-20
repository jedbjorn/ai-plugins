---
name: brand
description: Builds or changes the owner's brand profile for presentations (brand/brand.json) - interviews them, reads whatever they have that shows their brand in any form (a website address, a PDF brand guide, Word or PowerPoint files, logos, screenshots, an old deck, a video-pipeline brand file) or starts from nothing with three contrasting directions, then draws a specimen of every slide layout in that look and revises it with the owner until they approve. Use at first setup, when the owner says "brand", "brand standards", "colours", "fonts", "logo", "make it look like us", "here is our style guide", or wants to change how their decks look or sound.
argument-hint: "[sources: addresses, files or folders] [what to change: colours | type | mark | motion | voice]"
---

# The brand profile

One file, `<workspace>/brand/brand.json`, says what the owner's decks look and sound like. Every deck is drawn
from it, so a change there changes every deck at its next build. This skill writes it **with** the owner: they
may bring a full guide, a website, a few pictures, or nothing, and the file is developed in the conversation
either way. It is proved on a specimen, one slide of every layout in their look, before any real deck exists.

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Quote every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## How to run it

- **Show the look, do not describe it.** Every choice is drawn in the specimen and seen by the owner.
- **Read before asking.** Ask what they have before asking what they want.
- **A reading is not a decision.** What the tool finds in a source is evidence. A value enters `brand.json`
  when the owner gave it, or saw it drawn and agreed. Record where each came from in `taken_from`.
- **Their rules outrank your taste.** If a guide says the accent is orange, it is orange. If it will not read
  on a slide, show them the problem on the specimen and let them choose the remedy.
- **Keep their words**, with the date, under `notes`.
- **Fonts and logos have owners.** Use files the owner supplies or open-licence ones; say which and from
  where; never carry a commercial typeface into a deck on a guess.

## Who does what

| Step | Tier |
|---|---|
| 1. The interview | design, with the owner |
| 2. Reading the sources | `reader` agent (`sources.md`), while the interview goes on |
| 3. Proposing the roles; the three directions when there is nothing | design |
| 4. Writing `brand.json`, drawing the specimen, fixing what the check flags | bulk for the runs; design for every value |
| 5. The specimen review | design, with the owner |

Rules: `../../delegation.md`. With one or two small sources, read them yourself.

## Steps

### 1. Ask what exists (round one)

In one round:

1. Is there a brand guide, in any form? A PDF, a page on an intranet, a slide master, a design-tool export.
2. A website or product whose look is theirs? The address is enough.
3. Things already made in this look: a past deck, a proposal, a one-pager, a letterhead, social graphics.
4. The logo, as a file (SVG is best; a PNG works)? Which version goes on a light ground, which on a dark?
5. Rules that are not written down: colours that are never used, a typeface someone insists on, a tone.

Take anything in any form: an address, a file, a folder, a photograph of a printed page. If they have a
video-pipeline workspace, its `brand/brand.json` is already half of this file: start from it.

"Nothing yet" is a complete answer. Go to step 3b.

### 2. Read what they gave

```sh
python "$P"/ingest.py <address or file or folder>... --out "<workspace>/brand/sources"
```

It reads a web page with its stylesheets and logo pictures, a PDF's typefaces, words and pages, an Office
file's theme and pictures, a picture's palette, and anything text-like for colour codes and font names; it
writes a folder per source, `findings.json` and `swatches.png`, and prints the short form. Hand this to the
`reader` agent with `sources.md` when there are several sources; otherwise run it and follow `sources.md`
yourself.

Then look, yourself, at what the reading points to: `swatches.png`, the picture of the page or the sheet of
PDF pages, and each logo candidate. The counts say how often a colour appears in a stylesheet, not what the
brand is; the picture says what a person sees.

Read the guide's own words too (`text.txt` beside a PDF or Office report, and the `written` lines in
`report.json`): named colours, minimum sizes, clear space around the logo, how the organisation sounds. Those
are rules; the counts are only usage.

### 3a. Propose the roles (when there was something to read)

A deck needs each colour to have a job. From the reading, propose:

| Role | Job |
|---|---|
| `background` | The slide's ground. |
| `text` | Headings and body. Needs 7 to 1 against the background. |
| `accent` | Rules, small labels, numbers, the active item. Used sparingly. |
| `highlight` | The emphasised words in a heading. Often the accent; sometimes a brighter step of it. |
| `secondary` | A second colour for diagrams and focus, where one accent cannot carry two meanings. |
| `surface` | Frames and panels a step off the background. |

and the three type roles (`display` for headings, `body`, `label` for small capitals and numbers). Say for each
where it came from ("the site's `--ink`", "page 4 of the guide", "the logo"). Where the sources disagree (the
guide says one blue and the site uses another), put the question to the owner; do not average.

If the brand's typefaces are commercial and no files were supplied, ask for the files (their licence usually
covers their own presentations). Until they arrive, choose the nearest open-licence face, say that it is a
stand-in, and record it in `notes`.

### 3b. Three directions (when there was nothing)

```sh
python "$P"/deck.py directions "<workspace>/brand/directions"
```

It writes three starter brands that differ in kind, not in shade, each with its specimen: a quiet light one in
one sans; a dark editorial one with a serif and italic emphasis; a bright heavy one with no index beside the
slides. Look at each `specimen.jpg` yourself, then show the owner all three and ask which is nearest, and what
they would take from the others. People who cannot describe a look can always choose between pictures.

Ask what the work is and who it is for before they choose, and say which direction you would start from and
why: the look should fit the subject, not only the taste.

```sh
python "$P"/deck.py adopt "<workspace>/brand/directions/<name>" "<workspace>/brand"
```

Then mix in what they liked from the others by hand (step 4), and delete `brand/directions/` once they have
chosen: options that are not taken are not kept.

### 4. Write the file and draw it

Write `<workspace>/brand/brand.json`. Every key is explained in `keys.md` beside this file. Put font files in
`brand/fonts/` (with their licence text) and the mark in `brand/logo/`:

```sh
python "$P"/deck.py fonts                                   # the open-licence fonts that come with the package
python "$P"/deck.py fonts "<workspace>/brand" Manrope-Variable.ttf
python "$P"/deck.py specimen "<workspace>/brand/brand.json"
```

The specimen command builds one slide of every layout in this brand, measures it in a browser, prints `PROBLEM`
lines (colours too close to read, text that does not fit) and `NOTE` lines (a typeface with no file), and
writes `brand/specimen/specimen.jpg` and an `index.html` that can be opened and clicked through.

Look at `specimen.jpg` yourself first. Fix what is wrong before the owner sees it: an accent that vanishes on
the background, a heading face so narrow or wide that the scale needs `type.heading_scale`, emphasis that
reads as an error, a mark that is lost at the size of the index.

### 5. Review it with the owner

Show them `specimen.jpg`, and tell them they can open `brand/specimen/index.html` to see it move. Ask about
what they are looking at, piece by piece:

- the ground and the type: is this their colour, at the right weight?
- the emphasis in headings: colour only, or italic too?
- the small labels: capitals or as written; which separator;
- the frame around footage: square or rounded corners;
- the index beside the slides, or slides alone (`deck.chrome`);
- the pace: by default a build waits a second, draws for a second and rests a second (`deck.motion`); a quick
  brand wants it shorter;
- the diagrams: do the line weights and the second colour look like theirs?

Revise the file and draw it again until they say it is theirs. "Fine" on the first look is not that; ask what
they would change.

### 6. The voice (round two)

A deck is also words. Ask for something they wrote and are happy with (a page of the site, a past deck's
opening, a proposal's summary) and write into `voice`:

- `tone`: three or four plain adjectives they agree with;
- `say`: words and constructions that are theirs;
- `avoid`: words they would never use, claims they will not make.

And into `graphics`, in a sentence or two each: what their diagrams should look like (`diagrams`), and what
pictures belong in their decks (`imagery`: real screens only, photographs, no stock, no generated pictures).
With nothing to go on, leave these empty and fill them from the first deck's redlines.

### 7. Finish

```sh
python "$P"/deck.py show --dir "<workspace>"      # must show no PROBLEM lines under the brand
```

Write `style` (a few sentences on the brand for whoever writes slides later) and `taken_from`. Tell the owner
what is theirs, what is a stand-in (a font awaiting its file, a mark not yet supplied), and that every deck
picks up a change to this file at its next build.
