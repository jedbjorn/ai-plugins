---
name: draft
description: Turn raw footage into a draft video - takes a recording the user points at, sets up the project and video folders, transcribes it, plans the edit from the transcript as a paper edit, renders and verifies the cut, adds the brand's title card, chapter cards, labels and b-roll, and builds a review page of what is in, what is out and what needs a decision. Use when the user points at raw footage or a new recording, says "process this", "make a draft", "rough cut", "edit this", "start a new video", or sends redlines on a draft.
argument-hint: "[raw footage or project folder] [what to change]"
---

# From raw footage to a draft

```
source/  raw footage      ->   content/YYYY-MM-<slug>/  the draft      ->   headshot          ->   published/YYYY-MM-<slug>/
         as it arrived          review page, rough cuts                      the owner picks        what goes online
         (this skill reads it)  (this skill makes it)                        (headshot skill)       (publish skill)
```

Read the transcript, decide what stays as text, and let the tools find the cut points. The owner reviews a page
and a rough cut, not a timeline.

`P` is the tools folder: `${CLAUDE_SKILL_DIR}/../../tools`. Each tool's usage is at the top of its file. Start
with the profile:

```sh
python3 $P/channel.py show          # run in the workspace or any folder below it; stops if setup has not been done
```

It prints the workspace root, the brand file (`$B` below), the facecam box in both orders, the language, the
glossary and the privacy patterns. With no `channel.json`, run the `setup` skill first. Use these values; do not
guess a brand, a facecam corner or a spelling.

## Where everything goes

```sh
python3 $P/channel.py project <name>            # a new subject: source/ assets/ content/ published/ README.md
python3 $P/channel.py video <project> <slug>    # a new video in it: content/YYYY-MM-<slug>/ with edit/ and work/
```

```
<project>/
    README.md                    layout, the recording, build commands, what is blurred, transcript spellings
    source/                      raw footage as it arrived; never edited, never cut from directly once a blurred copy exists
    assets/graphics/             title card, chapter cards, callouts
    content/YYYY-MM-<slug>/      the draft. Its top level is the owner's:
        paper-edit.html              the review page, opened first
        rough-cut-vN.mp4             the cuts
        thumbnails/                  (made at publish)
        edit/                    yours: the edit as data. paper-edit.json, paper-edit-notes.json, overlays.json,
                                 mask-boxes.json, reel.json, the overlay report, any script written for this video
        work/                    yours: everything that can be made again (audio, transcript, working copy, renders, sheets)
    published/                   made by the publish skill
```

- **Keep the top of the video folder clean.** The owner opens it to look at the page and the cuts. Every JSON
  file and every script goes in `edit/`; every intermediate goes in `work/`. If a tool writes somewhere else,
  move the file or pass it a path.
- Run commands from the video folder. Paths inside the files in `edit/` are relative to the video folder
  (`../../assets/graphics/title.mp4`), not to `edit/`.
- If the footage is on another machine or folder, copy it into `source/` (copy, never move) and work from the copy.
- Is this a new subject or another video for an existing project? If the owner did not say and it is not
  obvious from the footage, ask; everything else has a default.
- Write the README as you go, not at the end: the next session starts from it.

## Who does what

The profile names two tiers of model (the `agents` row of `channel.py show`). The same row gives the path of
`delegation.md`, the rules for handing work to an agent: which tier you are, what a brief holds, what comes
back, what a bulk agent must not decide. Read it before the first hand-over. Hand the work over as
the table says. With `delegate` off, do the steps in order yourself; the question it sets for design work
still applies.

| Steps | Who | Hand-over |
|---|---|---|
| 1, 2 intake, transcription | this session | a few commands; not worth an agent |
| 3 redaction | one `bulk` agent | started as soon as the footage is in; runs beside step 4 |
| 4 paper edit and its notes, and the lines for the title and chapter cards | **`design`** | the one full read of the transcript; sends back the two files and the card lines |
| 5 to 7 resolve, render, verify, graphics, overlays, the page, the checks | one `bulk` agent, start to finish | gets the card lines; sends back the cut, the pins it made, each check's numbers |
| 7 the review, the owner's redlines; 8 approval and deleting | this session | a redline that changes what is kept or said goes to `design`; the re-render to `bulk` |

## Steps

### 1. Take in the footage

- `ffprobe` every clip: size, frame rate, length, audio tracks. Measure each track's level; some are silent.
- A take recorded as several clips is joined first without re-encoding
  (`ffmpeg -f concat -safe 0 -i work/concat.txt -map 0:v:0 -map 0:a:<track> -c copy work/source-joined.mp4`), so
  the transcript, the paper edit, the overlays and the blur boxes share one clock. Table the clips and their
  start times in the README.
- Contact sheets, one frame every 15 to 30 seconds with the time burnt in, answer "what is on screen". Put
  `drawtext` before `fps` or the times are wrong.

### 2. Transcribe

```sh
ffmpeg -i work/source-joined.mp4 -map 0:a:0 -ac 1 -ar 16000 work/audio.wav
uv run --python 3.12 --with faster-whisper $P/transcribe.py work/audio.wav work --language <language> --prompt "<glossary>" --model <model>
```

Language, glossary and model come from the profile (`channel.language`, `recording.glossary`,
`recording.transcribe.model`). Whisper runs on the CPU: about two minutes for forty minutes of speech on
sixteen cores. The first run downloads the model (about 1.6 GB for `large-v3-turbo`) into the Hugging Face
cache in the home folder, once for all projects; say so before starting it on a machine that has not run it.

Read `work/transcript.txt` in full. Note how the transcriber spells the names (the profile's `mishearings` lists
the known ones): phrases in the paper edit must use the transcript's spelling. Add new ones to the profile and
the README.

### 3. Personal details, before any cut

If the footage shows a screen, run the `redact` skill now. From then on the source for every render, still,
thumbnail and Short is `work/source-masked.mp4`.

### 4. The paper edit

Write `edit/paper-edit.json`: the list of keeps in the order they will play, each by its first and last words
(format: `cutlist.py`). Work from the transcript, the contact sheets and the owner's outline if they have one.

- Cut restarts, repeats, dead air and tangents; keep the owner's way of speaking. Do not tidy them into
  someone else.
- The order may change. Where the take was recorded out of order, look for hand-over sentences ("that brings us
  to", "another thing I talked about"); they are usually in the recording, attached to another place.
- A cold open is one strong line from later in the video, placed first.
- Slow speech while typing cuts well as two or three short keeps.
- If the take is mostly continuous talk there is little to remove. Say so, and list the stretches of content
  that could go with their lengths, instead of promising a tighter cut.

Write `edit/paper-edit-notes.json` beside it (format: `paper_edit_html.py`): a summary, why each larger stretch
is out, the decisions that are the owner's with what the cut does now, pickups worth recording, and every place
where what is said differs from the screen, the data or the product's own documentation.

### 5. Resolve, render, verify

```sh
python3 $P/cutlist.py resolve work/transcript.json edit/paper-edit.json work/resolved.json --audio work/audio.wav
python3 $P/cutlist.py render  work/resolved.json work/source-masked.mp4 work/cut.mp4
ffmpeg -i work/cut.mp4 -ac 1 -ar 16000 work/cut.wav
uv run --python 3.12 --with faster-whisper $P/transcribe.py work/cut.wav work/verify
python3 $P/verify_cut.py work/resolved.json work/verify/transcript.json
```

`resolve` prints each keep with its length: one far longer than its text carries a pause (see below).
`verify_cut.py` compares what the cut says with what was meant. For each flagged cut,
`cutlist.py inspect work/transcript.json work/audio.wav SECONDS`, pin it with `start_at` or `end_at` in the
paper edit, and repeat until nothing is flagged.

### 6. Graphics

All from the brand file; pass no colours, fonts or durations of your own. The brand decides how long cards
stay and whether they have sound.

```sh
python3 $P/title_card.py $B ../../assets/graphics/title.mp4 --eyebrow "…" --line "…" --line "i:…"       # inserted: {"section": "Title", "insert": "…"}
python3 $P/title_card.py $B ../../assets/graphics/part-1.mov --overlay --eyebrow "Part 01" --line "…"  # laid over speech at a section's start
python3 $P/lower_third.py $B ../../assets/graphics/label.png --eyebrow "…" --title "…" --stat "…"      # label for a clip
python3 $P/callout.py $B ../../assets/graphics/callout.mov --eyebrow "Correction" --text "the way a *human* would"
```

- Follow `edit.title_card` and `edit.chapter_cards` in the profile. Chapter cards name what the viewer gets.
- A slip that changes the meaning of a main point gets a callout at the moment it is said (`edit.corrections`),
  with `from` a tenth of a second before the word it answers.
- Write on-screen text in the brand's voice (`style` in the brand file): short, the owner's own phrases.

List them with any b-roll in `edit/overlays.json` (format: `overlay.py`; times are in the recording) and render:

```sh
python3 $P/overlay.py work/resolved.json work/cut.mp4 edit/overlays.json rough-cut-v1.mp4 --facecam W:H:X:Y
```

### 7. The review page and the checks

```sh
python3 $P/paper_edit_html.py work/transcript.json work/resolved.json edit/paper-edit-notes.json paper-edit.html \
        --overlays edit/rough-cut-v1.mp4.overlays.json
```

Before showing anything: look at a sheet of frames from the cut (every card readable, nothing over the
facecam, no black frames); if a blurred copy was made, scan the cut as the `redact` skill's step 6 says; and
list the video folder: only the page, the cuts, `thumbnails/`, `edit/` and `work/` at the top.

Then give the owner one review: the page to open first, the cut and its length against the recording, what is
out, the decisions with your recommendation for each, the differences between what is said and what is true,
what was checked. **End it with the headshot question** (the `headshot` skill, step 1) when the profile puts a
face on the thumbnails: while they watch the draft they note a time where they like how they look, and hand it
back with their redlines or their approval.

Revise on their redlines as `rough-cut-v2.mp4` and so on. Earlier versions stay only until one is approved.
When the work on a version is done and it is with the owner, clear the render leftovers:

```sh
python3 $P/tidy.py .            # lists what would go, with sizes
python3 $P/tidy.py . --apply    # cut segments, frames, sheets, verify audio, test renders
```

### 8. Approved

When they approve a draft, say which file you take as approved and update the README. Delete the versions that
were not approved (`python3 $P/tidy.py . --approved rough-cut-vN.mp4 --apply`). Then the `headshot` skill with
their timestamp, and the `publish` skill when they ask for the release.

## Problems seen before

- **Whisper's word times drift by up to 0.4 s around pauses.** Snapping cuts to quiet (`--audio`) fixes most;
  the verify step finds the rest.
- **A word after a long silence can be timed at the start of the silence** (30 s early in one take, 1.5 s in
  another), so a keep that starts on it carries the pause, or the word leaks into a neighbour. Pin `start_at`.
  If a re-transcription hears a word the cut list does not expect, test by transcribing from two or three start
  points a few hundredths apart.
- **No quiet gap at a flagged cut**: print the loudness of `work/audio.wav` in 20 to 40 ms steps around it, find
  the dip between words and pin the cut there, or move the cut to the nearest real silence and drop the word.
- **Hyphenated words are split** ("plug -in"): write them as two words in a phrase, or `to` ends a word early.
- **A phrase used twice** needs `near` (seconds) to pick the right one; an overlay on a line used twice needs
  `section` or `keep`.
- **Sound under a card** comes out hotter than the voice after loudness normalisation; if the brand uses one,
  measure the card's stretch of the finished cut against a stretch of speech and set the gain.
- **Long renders** run in the background; prepare the graphics, the notes and the README meanwhile.
- **Disk.** A forty-minute recording leaves two or three gigabytes of segments, frames and working copies in
  `work/`. Nothing rejected and nothing spare is kept: test renders and dense frame dumps go when they have
  answered their question, superseded cuts go on approval, and `tidy.py` clears the rest. Never write
  intermediates outside `work/`.
- More notes from past edits, by run, are in `lessons.md` beside this file.
