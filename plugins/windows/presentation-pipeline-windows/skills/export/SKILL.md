---
name: export
description: Makes what gets handed over from a finished presentation and proves each one - a zip that works offline on someone else's machine (checked from the unzipped copy), a PDF with one slide per page, and a video of the deck with its diagrams building and its clips playing, planned as a timeline and verified after encoding. Writes the handoff note. Never uploads, posts or sends anything. Use when the owner says "export", "package it", "send me the zip", "make a PDF", "make a video of the deck", "LinkedIn video", "record the presentation", or a deck is approved and needs to be delivered.
argument-hint: "[deck folder] [zip | pdf | video] [length in seconds]"
---

# Hand it over

A deck that works on its maker's machine is not yet delivered. This skill makes each output the owner asked
for and proves the thing itself: the unzipped copy, the pages of the PDF, the frames of the video.

It makes files. It does not upload, post, email or host them, whatever the destination: that is the owner's
act (`delivery.publish` in the profile).

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Quote every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## Who does what

| Step | Tier |
|---|---|
| 1. Which outputs; for a video, its length and purpose | design, with the owner |
| 2. The final check, the zip, the PDF | bulk, or yourself: each is one command |
| 3. The video's plan: what is in, what is cut, how long each part stays | design (`video.md`) |
| 3. Recording and verifying | bulk (`video.md`) |
| 4. The handoff note | design |

The three outputs share no files and can be made at the same time.
Rules: `../../delegation.md`.

## Steps

### 1. What is wanted

The profile's `delivery.outputs` is the default (`deck.py show`); ask only if this deck differs or the
default includes a video, whose length and purpose are always a question:

- **the whole talk**, for people who missed it: every slide, every stage and clip, at a pace to read;
- **a short cut** for a feed or a teaser, with a length (30, 60, 90 seconds): highlights only.

A stand-in still in the deck, or a `NOTE` about a font with no file, is raised now, before anything is made.

### 2. Check, zip, PDF

```sh
python "$P"/deck.py build "<deck>"
python "$P"/check.py all "<deck>/dist" --out "<deck>/review"     # must end: all checks passed
python "$P"/deck.py package "<deck>"                             # export/<slug>.zip
python "$P"/deck.py pdf "<deck>"                                 # export/<slug>.pdf
```

`package` makes the zip from `dist/` alone, unzips it somewhere fresh and runs the offline check on that
copy: the web blocked, every slide opened, every clip started, the notes window opened. Its lines are the
proof; quote them in the handoff. It prints the size and a checksum.

- **Notes travel with the deck.** A package carries the speaker notes, and whoever opens it can read them.
  `package` says so. For a copy going to a client, ask the owner, and use
  `python "$P"/deck.py package "<deck>" --without-notes` for a copy with none.
- **Size**: a deck with footage is tens of megabytes. Say the size; if it is over what email carries, say so
  and let the owner choose how to send it. Do not upload it somewhere to make it easier.

`pdf` prints one slide per page with every diagram complete and a still for each clip. It reports a
`PROBLEM` if the page count is not the slide count. Look at it before handing it over (open the file, or read
its pages as pictures): a PDF is a leave-behind and has no notes, no motion and only the first item of each
gallery.

### 3. Video

Follow `video.md` beside this file. In short: write the plan as data, record it in real time, read the
verification's lines and look at its sheet of frames.

```sh
python "$P"/record.py plan "<deck>/dist" [--seconds 90] --out "<deck>/export/plan.json"
# the design tier edits plan.json: this is the edit
python "$P"/record.py run "<deck>/dist" "<deck>/export/plan.json" "<deck>/export/<slug>.mp4"
```

### 4. The handoff

Write it to the owner, and into the deck's `README.md` under "Delivered", with the date:

- each file, with its full path and size;
- how to open and drive the deck (it is also in `README.txt` inside the package): open `index.html`; the keys;
  for two screens, extended displays, Presenter on the one only they see;
- what was proved, as the tools printed it: the layout, offline and runtime lines; the package's line; for a
  video, its length, size and encoding, and that it is silent;
- what is real, illustrative and planned in the deck, from the README's record; which clips have shortened
  waits;
- what was not tested (a browser, a projector, a platform's upload rules);
- that nothing was published, and that publishing is theirs to do.

Say nothing was "tested offline" or "complete" beyond what the lines show.
