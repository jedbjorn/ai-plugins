---
name: publish
description: Package an approved video cut for release - the published folder with the final video, a choice of thumbnails in the brand's layout, the upload text with chapters, a vertical Short with cover and its own upload text, all following the owner's channel profile. Files only, nothing is uploaded. Use when a draft or cut is approved and the user says publish, release, ship it, "get it into published", "it's done", or asks for the thumbnail, the Short, the description or the upload text.
argument-hint: "[project folder or cut file] [what to redo: thumbnails | text | short]"
---

# Publish an approved draft

`source/` raw footage -> `content/` the draft (draft skill) -> the owner's headshot (headshot skill) ->
**`published/` what goes online (this skill)**.

Take a cut the user has approved and produce everything they need to upload it by hand. Run straight through
without stopping for approval, then show everything once at the end and revise on their redlines.

**Never upload, post or schedule anything.** The output is files in a folder.

## Where things are

`P` is the tools folder: `${CLAUDE_SKILL_DIR}/../../tools`. Start with the profile; do not assume project names,
a brand or a house style.

```sh
python3 $P/channel.py show          # run in the project folder; stops if setup has not been done
python3 $P/channel.py show --json   # the same, with every setting
```

- **Profile** (`channel.json`, found above the project): `publish` says how many thumbnails to offer and
  whether the presenter's face is on them, how the descriptions sound, which links go under every video,
  whether a Short is made and how long; `privacy` lists what must not be on screen; `recording.facecam` is the
  camera corner. With no `channel.json`, run the `setup` skill first.
- **Brand** (`$B`, the brand file the profile names): colours, fonts, card timing and the thumbnail layout.
  Pass no colours, fonts or layout of your own.
- **Project**: a folder under the workspace root with `README.md`, `content/<video>/` and `published/`. If the
  user did not name it, it is the project of the cut they just approved. Read its `README.md` first: it says what
  is blurred, which file to cut from, and how the transcript spells names.
- **Video folder** (`content/<video>/`): `edit/paper-edit.json`, `work/resolved.json`, `work/transcript.json`,
  `work/audio.wav`, the approved cut, and the working copy of the recording that every picture must come from
  (the blurred copy, usually `work/source-masked.mp4`, when the project has one).

If there is no approved cut, or it is not clear which file is approved, ask. Everything else has a default
below or in the profile. Where this file and the profile differ, the profile wins: it is the owner's.

## What it makes

```
published/YYYY-MM-<slug>/
    <slug>.mp4                   copy of the approved cut
    thumb-a-<word>.jpg           thumbnails, 1280x720, as many as publish.thumbnails.options
    thumb-b-<word>.jpg
    thumb-c-<word>.jpg
    youtube.txt                  title, alternatives, description, chapters, links, tags, notes
published/YYYY-MM-<slug>-short/
    <slug>-short.mp4             1080x1920, as long as publish.short.seconds; only if publish.short.make
    cover.jpg
    youtube-short.txt
content/<video>/thumbnails/      headshot.jpg (chosen by the owner in the headshot skill) and the thumbnails' working copies
content/YYYY-MM-<slug>-short/    edit/reel.json and work/ for the Short
```

The slug is two to four plain words for the subject (`fai-browser-demo`, `mcp-tooling-deep-dive`). The newest
folder under any project's `published/` is the model for format, and `publish.description.model` in the profile
names the model for tone: read them before writing new text. On a first release there is no model; follow
step 5 and the profile's `voice`.

## Who does what

The profile names two tiers of model (the `agents` row of `channel.py show`). The same row gives the path of
`delegation.md`, the rules for handing work to an agent; read it before the first hand-over, and hand the
work over as the table says. With `delegate` off, do the steps in order yourself; the question it sets for
design work still applies.

| Steps | Who | Hand-over |
|---|---|---|
| 1 the copy and its scan | this session | a few commands on a dump that exists |
| 2 chapters; 4 each thumbnail's idea, headline and moment; 5 the upload text; 6 the Short's line and beats | **`design`**, in one pass | reads the cut's text once from `work/resolved.json`; writes `youtube.txt` and `edit/reel.json`, sends back the thumbnail specs |
| 4 crops and renders of the thumbnails | one `bulk` agent | gets the specs; sends back the files and what collided or could not be read |
| 6 stills, crop coordinates, render, verify, scan, cover | one `bulk` agent, beside the thumbnails | fills the crops into `edit/reel.json`; changes no beat or wording |
| 3 the headshot; 7 the review; 8 every deletion | this session | the owner's picks and `tidy.py --apply` are never handed over |

## Steps

### 1. The video

Copy the approved cut to `published/YYYY-MM-<slug>/<slug>.mp4`. Record its length and size (`ffprobe`).

Check the copy, not the working file, for personal details. Use the profile's `hide` and `ask` patterns and
any the project README adds, and always a control pattern that is certainly on screen, so a clean result means something:

```sh
python3 $P/screen_text.py read  published/.../<slug>.mp4 work/screen-text-published.json --ignore X:Y:W:H   # facecam corner
python3 $P/screen_text.py find  work/screen-text-published.json --pattern '...' --pattern '...'             # expect 0 stretches
python3 $P/screen_text.py find  work/screen-text-published.json --pattern 'a phrase on screen' --expect-hits  # the control
```

If anything is found, stop and fix the working copy (`mask.py`), re-render the cut, and start this step again.
Do not blur the published file directly.

### 2. Chapter times

Take them from `work/resolved.json`: every keep has `section`, `out_start` (seconds in the cut) and `text`.
Print them as `m:ss section first-words`, then choose 12 to 22 moments a viewer would jump to. A section's
first keep is a chapter; add one inside a long section where the subject changes. Name chapters by what the
viewer gets, not by the section label ("Why it types like a person", not "Slow on purpose").

YouTube needs the first line to be `0:00`, at least three chapters, each 10 seconds or longer, no blank lines.

### 3. The headshot

Skip this step when `publish.thumbnails.face` is false or the brand's layout has no place for a face.

The face on the thumbnails is `thumbnails/headshot.jpg`, chosen by the owner in the `headshot` skill, the step
between draft and publish. If the file is not there, do not pick a face yourself: run the `headshot` skill (it
asks the owner for a timestamp in the draft, shows them fifteen seconds of frames from there and keeps the one
they choose). While you wait for their answer, do every step that does not need it (1, 2, 5 and 6); the
thumbnails wait for the headshot.

### 4. The thumbnails

Make `publish.thumbnails.options` of them. All use the brand's layout (`thumbnail.layout` in the brand file;
`thumbnail.py` picks it up when `--layout` is left out), so the user chooses between ideas, not between
layouts: they differ in headline and graphic. The layouts and what each wants are at the top of `thumbnail.py`.
For the `card` layout (short title on the left, one graphic as a tilted card on the right, the face in a circle
over the card's lower corner):

```sh
python3 $P/thumbnail.py $B thumbnails/thumb-a-<word>.jpg \
    --image work/thumb/card-a.png --image thumbnails/headshot.jpg \
    --pill "PRODUCT · PLATFORM" --line "First line" --line "b:second line." \
    --sub "A short line under it" --chips "ONE / TWO / THREE"
```

- **Headline**: two lines, about three words each, the second in the brand's highlight colour (`b:` prefix). One idea per
  thumbnail: what it is, what is surprising about it, why it matters. Use the user's own phrases from the video
  where one fits. It should not repeat the video title word for word.
- **Graphic**: a crop of the recording that shows the idea at a glance. Crop 4:5 (for example 400x500), tight
  enough that its largest text is readable when the thumbnail is 320 px wide. Take it **from the blurred working
  copy**, not from the original clips, and choose a moment without the mouse pointer over the subject. A number
  or one strong UI element beats a full window.
- **Sub**: at most about 26 characters at the default size, or it runs under the card. **Pill**: product and
  platform. **Chips**: three related names or facts.
- Look at them together, at full size and scaled to 320 px wide. Fix anything that collides or cannot be read.

Copy them to the published folder. Do not pick for the user; say which you would choose and why.

**When the user has chosen**, delete the thumbnails they did not choose, in `thumbnails/` and in the published
folder, with the graphics cropped only for those. Update the `THUMBNAIL` block of the upload text to the one
file. If they want a different idea instead, make it, and delete what it replaces once they have decided.

### 5. youtube.txt

Plain text, the blocks of `publish.description.blocks` in that order (copy the layout of the newest
`youtube.txt`). One file per platform in `publish.platforms`, named after it; what follows is YouTube's.

- `FILE`: file name, length, size in pixels.
- `TITLE`: one title, under 100 characters, the subject in the first 60. `ALTERNATIVES`:
  `publish.titles.alternatives` more, each a different angle.
- `THUMBNAIL`: the file names.
- `DESCRIPTION`: in the voice `publish.description.voice` describes. Two or three sentences on what the video is, then
  "What's in the video" as a numbered list following the sections, then any caution the product's own README
  gives (use its wording), then `Chapters`, `Links` (the video's own, then `publish.links`), optional
  `Corrections`, and one line of hashtags.
- `TAGS`: about `publish.description.tags`, comma separated.
- `BEFORE POSTING`: what the user must decide or check: which thumbnail, anything blurred, statements they may
  want to reconsider, anything you could not verify.

Rules for what is written:

- Every claim about the product comes from the recording or the project's repository. Where the user says
  something on camera that differs from the repository or the screen, list it under `Corrections` with its time
  and say in `BEFORE POSTING` that the block is optional.
  A slip that changes the meaning of a main point (saying "agent" for "human") also gets an on-screen callout
  at the moment it is said: make it with `$P/callout.py`, add it to `edit/overlays.json`, re-run `overlay.py` and
  replace the published copy. Offer this in the review for each such slip instead of waiting to be asked.
- Links are addresses seen in the recording, given by the user or listed in the profile. Follow
  `privacy.outside_services`: by default they are not opened to check, because the user's name and projects are
  not sent to outside services. Say in `BEFORE POSTING` where each one was seen.
- Times quoted anywhere in the file are times in the cut (from `resolved.json`), not in the recording.

### 6. The Short

Only when `publish.short.make` is true. One idea from the video, `publish.short.seconds` long, in the user's
words. Read the transcript for the strongest line
and open with it, even if it comes late in the video; then the request or problem, one or two facts, the result,
and a closing card that points to the long video. Five to seven beats.

Make the folder with `channel.py video <project> <slug>-short` and write its `edit/reel.json` (format: the top of `vertical.py`, and the newest `reel.json` in
any project; paths in it are relative to the Short's folder, not to `edit/`). `source` is the **blurred working copy**; `transcript` and `audio` are the video folder's;
`facecam` and `avoid` come from the profile's facecam box. Then:

1. Pull stills with a 200 px grid for each moment to show and read the crop coordinates off them.
2. `python3 $P/vertical.py edit/reel.json work/<slug>-short.mp4 --brand $B --workdir work` (add `--guides` for a
   first look at where phone UI covers the frame).
3. Look at a sheet of 12 frames from the result: each label readable, captions clear of the picture's key
   content, the facecam not over the subject.
4. Check the speech: extract the audio, `transcribe.py`, `verify_cut.py work/<slug>-short.mp4.resolved.json ...`.
   Fix every flagged cut (see Problems below) and render again.
5. Scan its on-screen text as in step 1 (`--fps 6`), with a control.
6. Cover: `vertical.py edit/reel.json ... --only 1 --no-captions`, then one frame from it as `cover.jpg`.
7. Copy the Short and the cover to `published/YYYY-MM-<slug>-short/` and write `youtube-short.txt`: `FILE`,
   `TITLE`, `ALTERNATIVES`, `DESCRIPTION` (three sentences, `[PASTE LINK TO THE LONG VIDEO]`, links, `#Shorts`
   first among the hashtags), `WHEN POSTING` (upload the long video first, set it as the related video, anything
   a sharp viewer may spot).

### 7. Finish

- Update the project's `README.md`: the published folders, the Short's folder and how to rebuild it.
- If the release taught something that should hold for every video (a preference the user stated, a new
  mishearing, a detail to hide), put it in `channel.json` or the brand file, with their words and the date.
- Give the user one review, in this order: where the files are; the thumbnails and your pick; the title and
  alternatives; the Short in one line per beat; what was checked and the result; what they have to decide. Then
  revise on their redlines.

### 8. Clean up

Nothing that was offered and not chosen is kept, and nothing that can be made again stays once the release is
accepted. Drafts are large; a channel's worth of leftovers fills a disk.

- At each decision: delete the options that lost (thumbnails, covers, alternate Short renders, test renders).
- When the user accepts the release:

```sh
python3 $P/tidy.py <video folder> <the Short's folder> --approved rough-cut-vN.mp4 --published          # lists, with sizes
python3 $P/tidy.py <video folder> <the Short's folder> --approved rough-cut-vN.mp4 --published --apply
```

  It removes the render leftovers, the working copies and audio in `work/`, superseded cuts, and the cut in the
  video folder when it is byte-for-byte the published file. It keeps `edit/`, the review page, the transcript and
  cut list, the headshot and the chosen thumbnail. Read the list before `--apply`; if something on it is not
  reproducible from `source/` and `edit/` with the README's commands, it was in the wrong folder: move it to
  `edit/` first. Tell the user how much was freed and that the blurred working copy is rebuilt from the README's
  commands if the video is ever cut again.

## Problems seen before

- **A caption's word count must equal the spoken words** of its `say` line; `vertical.py` stops otherwise. If a
  word should be in the caption, put it in the `from` phrase.
- **Whisper mistimes a word that follows a long silence** (an "oh" placed 1.5 s early). When `verify_cut.py`
  reports a leaked or clipped word and `cutlist.py inspect` shows no quiet gap, print the loudness of
  `work/audio.wav` in 20 to 40 ms steps around the cut, find the dip between words, and pin `start_at`/`end_at`
  there. A stray word at the very start of the Short can be confirmed by transcribing from two or three later
  start points.
- **A crop that leaves the frame** stops the render with the offending numbers; move its centre.
- **Blur boxes** must be made by `mask.py` (it blurs in RGB; blurring small boxes in YUV leaves green streaks).
  After any change to the boxes, re-read the working copy at 30 frames a second around each box's start and end:
  three frames a second can miss a detail that is on screen for a few frames.
- **`ffmpeg -vsync`** is gone in current builds; use `-fps_mode passthrough` with `select` and `tile`.
- **Contact-sheet times** are unreliable when `drawtext` follows `fps`; take times from the transcript.
- Long renders run in the background; the stills, the upload text and the Short's spec can be prepared meanwhile.
