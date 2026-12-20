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

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type. Each tool's usage is at the top of its file. Start
with the profile:

```sh
python "$P"/channel.py show          # run in the workspace or any folder below it; stops if setup has not been done
```

It prints the workspace root, the brand file (`$B` below), the facecam box in both orders, the language, the
glossary and the privacy patterns. With no `channel.json`, run the `setup` skill first. Use these values; do not
guess a brand, a facecam corner or a spelling.

## Where everything goes

```sh
python "$P"/channel.py project <name>            # a new subject: source/ assets/ content/ published/ README.md
python "$P"/channel.py video <project> <slug>    # a new video in it: content/YYYY-MM-<slug>/ with edit/ and work/
```

```
<project>/
    README.md                    layout, the recording, rebuild notes, what is blurred, transcript spellings
    source/                      raw footage as it arrived; never edited, never cut from directly once a blurred copy exists
    assets/graphics/             title card, chapter cards, callouts
    content/YYYY-MM-<slug>/      the draft. Its top level is the owner's:
        paper-edit.html              the review page, opened first
        rough-cut-vN.mp4             the cuts
        thumbnails/                  (made at publish)
        edit/                    yours: the edit as data. paper-edit.json, paper-edit-notes.json, overlays.json,
                                 mask-boxes.json, reel.json, the overlay report, any script written for this video
                                 (and, with the clips skill, montage-plan.json, broll-plan.json, media-manifest.json)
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
- Update the project README as you go. Keep terminal commands in the episode’s `edit/rebuild.md` and link to it from the README.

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
| 5 to 7 resolve, render, verify, graphics, overlays, the page, the checks | one `bulk` agent, start to finish | follows `cut.md`; gets the card lines; sends back the cut, the pins it made, each check's numbers |
| 7 the review, the owner's redlines; 8 approval and deleting | this session | a redline that changes what is kept or said goes to `design`; the re-render to `bulk` |

## Steps

### 1. Take in the footage

- When a channel scan exists, look up each requested recording with
  `python "$P"/audio_scan.py show ../../../work/audio.json --file FILE`.
  Scan missing or changed clips together with
  `python "$P"/audio_scan.py scan FILE... --report work/audio.json --json`.
  Inspect only relevant IDs with `audio_scan.py show work/audio.json --id N` for dimensions,
  frame rate, duration and audio tracks. Skip speech processing for silent footage. Check
  distinct tracks before choosing the mic. For cleanup, use [audio previews](../audio/SKILL.md)
  and record the chosen flags for the render.
- A take recorded as several clips is joined first without re-encoding
  (`ffmpeg -f concat -safe 0 -i work/concat.txt -map 0:v:0 -map 0:a:<track> -c copy work/source-joined.mp4`), so
  the transcript, the paper edit, the overlays and the blur boxes share one clock. Table the clips and their
  start times in the README.
- A contact sheet answers "what is on screen" (`python "$P"/frames.py sheet work/source-joined.mp4
  work/sheet.jpg --every 30`): one page of small frames with their times, a few pages for a long recording.

### 2. Transcribe

```sh
ffmpeg -i work/source-joined.mp4 -map 0:a:0 -ac 1 -ar 16000 work/audio.wav
uv run --python 3.12 --with faster-whisper "$P"/transcribe.py work/audio.wav work --language <language> --prompt "<glossary>" --model <model>
```

Language, glossary and model come from the profile (`channel.language`, `recording.glossary`,
`recording.transcribe.model`). Whisper runs on the CPU: about two minutes for forty minutes of speech on
sixteen cores. The first run downloads the model (about 1.6 GB for `large-v3-turbo`) into the Hugging Face
cache in the home folder, once for all projects; say so before starting it on a machine that has not run it.

For breath review, use [audio_gaps.py](../audio/SKILL.md#review-breaths-after-transcription)
on the original transcript WAV before marking any breath intervals.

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

Two things about phrases, or the cut points will not be found: hyphenated words are split by the transcriber
("plug -in"), so write them as two words; and a phrase used twice in the recording needs `near` (seconds) to
pick the right one.

Write `edit/paper-edit-notes.json` beside it (format: `paper_edit_html.py`): a summary, why each larger stretch
is out, the decisions that are the owner's with what the cut does now, pickups worth recording, and every place
where what is said differs from the screen, the data or the product's own documentation.

**The words on screen** are part of this step. Following `edit.title_card` and `edit.chapter_cards` in the
profile, write the title card's lines and one line per chapter card: chapter cards name what the viewer gets.
A slip that changes the meaning of a main point gets a callout at the moment it is said (`edit.corrections`):
write its text and the word it answers. A callout is a small card that slides in over the picture and out
again (`callout.py`); it also serves for a short note beside what is being said, such as a name, a number or
a link the viewer would otherwise miss. Use few, and only where the picture does not already show it. All of
it in the brand's voice (`style` in the brand file): short, the
owner's own phrases.

**Clips from the internet are optional.** When the owner asks for a montage of other people's clips to open
the video, or for news clips and screenshots laid over the sections ("spice up the sections", "pepper in
clips"), that is the `clips` skill: its plans are written here, beside the paper edit, by the same tier; its
build runs before step 6. Do not add other people's footage unless the owner asked for it on this video, and
say the rights point to them before any is fetched (`edit.clips` in the profile holds their standing choices).

### 5 to 7. The cut, the graphics, the page

These steps are in `cut.md` beside this file; whoever does them reads it. They take the paper edit, its notes
and the lines for the cards, and leave `rough-cut-vN.mp4` and `paper-edit.html` at the top of the video folder,
with nothing flagged by the cut check, the frames looked at, and the cut searched for personal details when a
blurred copy was made.

### 7. The review

Give the owner one review: the page to open first, the cut and its length against the recording, what is
out, the decisions with your recommendation for each, the differences between what is said and what is true,
what was checked. **End it with the headshot question** (the `headshot` skill, step 1) when the profile puts a
face on the thumbnails: while they watch the draft they note a time where they like how they look, and hand it
back with their redlines or their approval.

Revise on their redlines as `rough-cut-v2.mp4` and so on. Earlier versions stay only until one is approved.
When the work on a version is done and it is with the owner, clear the render leftovers:

```sh
python "$P"/tidy.py .            # lists what would go, with sizes
python "$P"/tidy.py . --apply    # cut segments, frames, sheets, verify audio, test renders
```

### 8. Approved

When they approve a draft, say which file you take as approved and update the README. Delete the versions that
were not approved (`python "$P"/tidy.py . --approved rough-cut-vN.mp4 --apply`). Then the `headshot` skill with
their timestamp, and the `publish` skill when they ask for the release.

## Problems seen before

- **Disk.** A forty-minute recording leaves two or three gigabytes of segments, frames and working copies in
  `work/`. Nothing rejected and nothing spare is kept: test renders and dense frame dumps go when they have
  answered their question, superseded cuts go on approval, and `tidy.py` clears the rest. Never write
  intermediates outside `work/`.
- Problems with cut points, renders and cards are in `cut.md`. More notes from past edits, by run, are in
  `lessons.md` beside this file.
