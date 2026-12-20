---
name: setup
description: First-run setup and onboarding for the presentation pipeline - checks the programs it needs, makes the workspace, records who presents and how (rooms, screens, notes, clicker, what may never be shown, what gets delivered), builds the owner's brand profile with them through the brand skill, and creates the first deck folder. Use when there is no presentations.json, when someone is new to the pipeline or says "set this up", "onboard me", "configure", when another presentation-pipeline-windows skill says setup is needed, or when the owner wants to change how they present, their privacy list or their delivery defaults.
argument-hint: "[folder to set up] [what to change: brand | speaking | privacy | delivery | models]"
---

# Set up the presentation pipeline for one person

The pipeline makes decks in its owner's style because two files say what that style is. This skill writes the
first with the owner and calls on the `brand` skill for the second.

```
<workspace>/                    the folder that holds the decks
    presentations.json          the profile: who presents, how, what must not be shown, what is delivered
    brand/
        brand.json              the look and the voice (the brand skill builds it with the owner)
        fonts/  logo/           the files a deck carries with it
        sources/                what was read to find the brand, and what was found
        specimen/               one slide of every layout drawn in this brand
    <deck>/                     one folder per presentation:
        brief.md -> outline.md -> deck.json -> dist/ -> export/
        who it is   the story     the deck      built      zip, PDF,
        for                       as data       deck       video
```

`P` below is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces: set it quoted, `P="…/tools"`, and keep the quotes around `"$P"` and every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## How to run it

- **Nothing in the starter files is a decision.** A value goes into either file only when the owner gave it,
  or saw it and agreed. Where they have no view yet, keep the starter value and say so in the summary.
- **Read before asking.** A site, an old deck and a brand guide answer most questions better than a form. Ask
  for those first.
- **Ask in short rounds**, three or four questions each, with a recommended answer where there is one. Do the
  work each round allows before the next.
- **Keep their words.** When the owner states a preference, record it with the date under `notes` in the file
  it belongs to. Later sessions read the files, not this conversation.
- Nothing personal leaves the machine. Reading the owner's own public site, when they gave its address, is fine.

## Who does what

Setup is a conversation with the owner, so the main session does it. One part is worth handing over: reading
the brand sources (the `brand` skill, step 2), to the `reader` agent, while the interview goes on.
`../../delegation.md` has the rules.

## Steps

### 0. Already set up?

```sh
python "$P"/deck.py show --dir <folder>
```

If it prints a profile, this is a change, not a first run: show what is set, ask what they want different, and
go to that step only. If it says there is no `presentations.json`, carry on.

### 1. Programs

```sh
python "$P"/deck.py check            # are the programs there
python "$P"/deck.py check --deep     # and can the browser be driven on this machine
```

For each one `MISSING`, give the install command and what does not work without it (`check` prints the
command beside each). Install only with the owner's go-ahead. What each does, in a sentence to the owner:

- **A browser**: Microsoft Edge, which is part of Windows 10 and 11 (Chrome or Brave work too). The pipeline
  drives it without a window to draw the specimen, to look at every slide at three screen sizes, to prove a
  deck works with no internet, and to record a video. Nothing is installed into it and no profile of theirs is
  touched; it runs beside an Edge they already have open. One in an unusual place is named with
  `DECK_BROWSER` (the full path to its `.exe`).
- **Python 3.10 or newer**, run as `python` (on Windows `python3` only opens the Microsoft Store):
  `winget install Python.Python.3.13`.
- **Pillow** joins the pictures of slides into one sheet, and reads the colours of a picture:
  `python -m pip install pillow`.
- **ffmpeg and ffprobe** make the still shown before a clip plays, and encode the video export:
  `winget install Gyan.FFmpeg`, then open a new terminal so the PATH is read again.
- `pdftoppm`, `pdftotext` and `pdffonts` are listed as `absent`, never `MISSING`: they only help read a brand
  guide that is a PDF. Leave them until one turns up; then poppler from MSYS2
  (`pacman -S mingw-w64-ucrt-x86_64-poppler`, with `C:\msys64\ucrt64\bin` on the PATH). Git for Windows
  ships a `pdftotext` of its own, which is enough for the words.

### 2. Where

The workspace is the folder that will hold the decks (the current folder unless they say otherwise).

```sh
python "$P"/deck.py init <workspace>      # writes presentations.json and brand/ from the starters; never overwrites
```

If it reports a `channel.json`, the folder is also a video-pipeline workspace and already has a
`brand/brand.json`. The two packages share that file's format. Tell the owner their video brand will be the
starting point for decks, and that only the deck's own parts will be added to it.

### 3. Who (round one)

The presenter's name as it should appear; their role and organisation; the contact a deck's last slide should
show; the language they present in. These fill `presenter` and `language`.

### 4. The brand

Run the `brand` skill now (`../brand/SKILL.md`). It interviews the owner, reads whatever
they have, draws the look and comes back with `brand/brand.json` and an approved specimen. Come back here when
it is done.

### 5. How they present (round two)

- **Where**: the rooms and screens they usually have (a projector, a large display, a laptop across a table,
  a video call). It goes in `speaking.rooms` in their words; a dim projector asks for more contrast than a
  display does, and the `brand` skill should hear of it.
- **Length**: how long a usual talk is (`speaking.usual_minutes`).
- **Notes**: whether they speak from notes (`speaking.notes`). If so, explain the presenter window now: a
  second window on their own screen with the notes, the next slide, a clock and the controls, while the
  audience sees only the slides. It needs extended displays, not mirroring (`speaking.second_screen`).
- **A clicker** (`speaking.clicker`): a clicker has one forward button. If they use one, recommend
  `"keys": "linear"` in the brand's `deck` block, where forward walks through a slide's stages and clips and
  then to the next slide. Without one, the starter mapping is Up and Down for slides and Left and Right
  within a slide. Page Down and Page Up step through everything in order either way.

### 6. What a deck may show (round three)

- **Evidence.** Read them the starter rule in `evidence.rule` and ask whether it is theirs: product footage is
  the real product doing what it is shown doing; waits may be shortened and results are never made up;
  fictional data in a real product is said to be fictional; a concept drawing is called an illustration.
  Change the words to theirs.
- **Never shown** (`privacy.never_show`): client names, people, figures, internal systems, anything under an
  agreement. Each entry has `what` and `said` (their words and the date).
- **Ask first** (`privacy.ask`): things that depend on the audience.

### 7. What gets delivered (round four)

- Which outputs they usually want (`delivery.outputs`): the deck `folder` they open from, a `zip` to send, a
  `pdf` to leave behind, a `video`.
- Whether decks must run with no internet (`delivery.offline`; the starter is yes, and it is what makes a deck
  safe on someone else's laptop).
- For video: the size, the frame rate and that it is silent unless they add narration afterwards
  (`delivery.video`).
- The pipeline makes files and never uploads, posts or sends them: `delivery.publish` stays `by hand`. Say so.

### 8. Which models do the work (round five)

Explain the two tiers in a sentence each: `design` decides the story, every word the audience reads and the
look; `bulk` runs the tools until the checks pass. Ask which model families they want for each, in order of
preference (`working.agents`). The top models cost the most: an owner who wants to spend less moves a cheaper
model up the `design` list. Ask whether the main chat should hand work to agents at all (`delegate`). The
starter lists are examples, not a decision.

### 9. The first deck

```sh
python "$P"/deck.py show --dir <workspace>      # must end with no PROBLEM lines
python "$P"/deck.py new <slug> --title "…"      # brief.md, outline.md, deck.json, README.md, assets/
```

Ask what their first presentation is and make its folder. Then explain the flow in three lines, with their own
paths: they fill in or talk through `<deck>/brief.md`, or hand over whatever they have written; the `outline`
skill turns it into a story they approve; the `build` skill turns that into a deck they open from
`<deck>/dist/index.html`, and they send redlines until it is theirs; the `export` skill makes the zip, the PDF
or the video.

### 10. Finish

Tell the owner, briefly: where the two files are; what is set from their answers; what is still a starter value
and will be asked when it first matters; and that the next step is the `outline` skill. To change anything
later they can edit the files or run this skill again; after a change to the brand, draw the specimen again
and look at it.
