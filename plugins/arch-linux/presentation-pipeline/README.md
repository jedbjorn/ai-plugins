# presentation-pipeline

**Platform: Arch Linux.** This build expects a Linux system (it runs its tools with `python3` and looks for
Chromium first). On Windows, install
[`presentation-pipeline-windows`](../../windows/presentation-pipeline-windows) from the same marketplace
instead; it does the same work with the same workspace files. Install this one with:

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install presentation-pipeline@ai-plugins
```

Make presentations that open from a folder with no internet, in the owner's own brand: slides with diagrams
that build in stages as the presenter talks, real product footage in steady frames, a second window with the
speaker's notes that follows the slides, and exports to a zip, a PDF and a video. It is a set of six Claude
Code skills, two agents and the command-line tools they drive.

Nothing in the package belongs to one person or one company. The look, the voice and the habits live in two
files in the owner's own folder. The first skill interviews the owner and writes them, reading whatever they
have that shows their brand: a website, a PDF guide, Word or PowerPoint files, a logo, screenshots, an old
deck. With nothing at all, it draws three contrasting directions to choose from and develops one with them.

A deck is data (`deck.json`). A tool builds it, and a real browser, driven without a window, proves every
slide: that it fits and reads at three screen sizes, that it asks nothing of the web, that the keys, the
timing, the clips and the notes window behave. So the expensive models decide what the deck says and how it
looks, and cheaper ones run the tools until the checks pass.

## Install

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install presentation-pipeline@ai-plugins
```

Then, in the folder that will hold your decks: `/presentation-pipeline:setup`.

Needs Python 3.10 or newer and a Chromium-family browser that is already installed (Chrome, Edge, Chromium or
Brave). Pillow joins the review pictures into sheets; `ffmpeg` makes stills for clips and encodes the video
export; poppler (`pdftoppm`, `pdftotext`, `pdffonts`) helps read a brand guide that is a PDF. There is no
Node, no Playwright and nothing to install into the browser. `python3 tools/deck.py check` lists what is
there and what is missing.

Built and tested on Linux. The tools look for the browser in the usual places on macOS and Windows as well,
but those have not been run yet.

## What is in it

```
presentation-pipeline/
├── .claude-plugin/plugin.json
├── skills/
│   ├── setup/      first run: programs, workspace, who presents and how, what may be shown, what is delivered
│   ├── brand/      the interview, reading any brand source, three directions from nothing, the specimen loop
│   │   ├── sources.md    reading sources with ingest.py and reporting what is in them
│   │   └── keys.md       brand.json, key by key
│   ├── outline/    brief -> story -> outline the owner approves -> deck.json
│   │   └── layouts.md    the fields and text budgets of every slide layout
│   ├── build/      deck.json -> dist/, checked in a browser; the review sheets; redlines
│   │   ├── diagrams.md   drawing a staged diagram in the brand's classes; custom slides
│   │   ├── checks.md     every line the build and the checks print, and what to do about it
│   │   ├── motion.md     how a deck behaves: keys, builds, clips, the notes window
│   │   └── lessons.md    what has gone wrong on real decks
│   ├── footage/    what a clip must show, honest capture, trimming and encoding, the record of what is real
│   └── export/     the zip (proved from the unzipped copy), the PDF, the video; the handoff
│       └── video.md      the video's plan as data, recording, reading the verification
├── agents/
│   ├── builder.md  runs the tools on one deck until the checks pass (Sonnet)
│   └── reader.md   reads brand sources and reports what is in them (Haiku)
├── delegation.md   which model does which work, and how a session hands work to agents
├── engine/         the deck's own stylesheet and script, and the notes window; drawn only from brand variables
├── tools/          the programs the skills run; each has its usage at the top of the file
├── templates/      starter profile, starter brand, three directions, the specimen deck, open-licence fonts
└── LICENSE         Apache 2.0
```

| Tool | What it does |
|---|---|
| `deck.py` | `check` the programs, `init` a workspace, `show` the profile and brand as resolved, draw three `directions` or a brand's `specimen`, make a `new` deck folder, `build`, export a `pdf`, `package` a zip and prove the unzipped copy |
| `ingest.py` | Reads brand sources in any form (a web address, PDF, Word, PowerPoint, Excel, pictures, SVG, stylesheets, a folder) and reports colours with their uses, typefaces, logo candidates and a guide's own words; draws a sheet of swatches |
| `brandkit.py` | Reads `brand.json`: roles to colours, fonts and their files, the deck's settings; writes the deck's stylesheet variables; says which colours will not read |
| `build.py` | `deck.json` to `dist/`: one folder with the page, the notes window, the brand's stylesheet, fonts and every asset; warns about text over its budget, missing alt text and stand-ins |
| `diagram.py` | Draws flows, layers, hubs and timelines from a few lines of data, staged and in the brand's classes |
| `check.py` | Opens the built deck in a headless browser: `shots` and contact sheets of every slide and place at three sizes, `layout` measurements, `offline` with the web blocked, `runtime` (keys, timing, clips, the notes window); `all` is one call |
| `record.py` | `plan` a video as a timeline of segments, `run` it (captures the real page over time, encodes H.264) and `verify` the file against its plan, with a sheet of frames |
| `browser.py` | Finds the installed browser and drives it over its DevTools protocol, standard library only |

## The two files that make it yours

Both sit in the owner's workspace, the folder that holds their decks, not in this package.

**`presentations.json`**, the profile: who presents and their contact, the language, where the brand file is,
how they speak (rooms and screens, from notes or not, a clicker, a second display), the evidence rule in their
own words, what must never be shown, what gets delivered (folder, zip, PDF, video; offline or not), and which
models do the design and the bulk work.

**`brand/brand.json`**, the look and the voice:

- `colors` is the palette under the brand's own names; `roles` says which colour does which job
  (`background`, `text`, `accent`, `highlight`, `secondary`, `surface`).
- `fonts` names the display, body and label families; their files sit in `brand/fonts/` and travel with every
  deck. `mark` is the logo.
- `type` holds the habits: label case, emphasis in headings, heading weight, tracking and scale.
- `deck` holds the frame and the pace: an index beside the slides or slides alone, square or rounded frames,
  the key mapping, and the timing of builds and clips.
- `voice` and `graphics` say how the words sound and what diagrams and pictures look like.

It has the same shape as the [video-pipeline](../video-pipeline)'s `brand.json`. One file can serve both: a
deck reads the roles it needs and ignores the rest.

## A deck, start to finish

```
<workspace>/
├── presentations.json
├── brand/  brand.json  fonts/  logo/  sources/  specimen/
└── spring-launch/
    ├── brief.md        who it is for, what they should do afterwards, how long, where
    ├── outline.md      one block per slide; approved before anything is built
    ├── deck.json       the deck as data
    ├── assets/         clips, pictures, diagrams
    ├── dist/           the built deck: open index.html. Replaced on every build
    ├── review/         contact sheets and check results
    ├── export/         the zip, the PDF, the video and its plan
    └── README.md       state, decisions, what is real, illustrative and planned
```

1. **`setup`** checks the programs, makes the workspace, asks who presents and how, and runs **`brand`**.
2. **`brand`** asks what exists, reads it, proposes which colour and typeface does which job, and draws a
   specimen: one slide of every layout in that look. The owner changes it until it is theirs.
3. **`outline`** settles the audience, the ask and the length, sorts every claim into real, illustrative or
   planned, and writes the story slide by slide. The owner approves it in words, where a change is cheap.
4. **`build`** draws the diagrams, builds, and runs the checks until they pass. The owner opens the deck and
   sends redlines.
5. **`footage`** replaces stand-ins with real recordings, prepared so that clips match.
6. **`export`** makes the zip, the PDF and the video, proves each, and writes the handoff.

## What a deck does

- Opens from `index.html` by double-click. No server, no internet, no installed fonts.
- Eleven layouts: title, points, story, split, media, gallery, quote, numbers, section, closing, custom.
- Diagrams build once on arrival, stage by stage, each stroke drawn over its own length, and hold. Left and
  Right step through the stages by hand.
- Clips start a moment after arriving, silent, one at a time, with their own controls. A clip the presenter
  paused stays paused.
- Up and Down change slide; Left and Right move within one. Or one forward key for a clicker.
- A separate notes window with the notes, the next slide, a clock and controls. The two windows accept
  messages only from each other.
- Scales with the window from a projector to a laptop; becomes a scrolling column on a phone.
- Honours reduced motion. Prints one slide per page with every diagram complete.

## What it will not do

- Upload, post, email or host anything. It makes files; publishing is the owner's act.
- Make up a result. Footage of a product is that product doing what it is shown doing.
- Carry a typeface or a logo it was not given the right to carry. The bundled fonts are open-licence
  (SIL OFL: Manrope, Instrument Sans, Instrument Serif, DM Mono), with their licence texts.

## Licence

Apache 2.0, see [LICENSE](LICENSE). The fonts in `templates/fonts/` are under the SIL Open Font License; each
has its licence beside it.
