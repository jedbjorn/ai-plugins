---
name: headshot
description: Select a reusable presenter portrait for a video thumbnail or extract and review new numbered headshot candidates from a timestamp.
---

# Select a presenter photo

Skip when `publish.thumbnails.face` is false. Unless a fresh selection is requested, prefer the existing
episode pick. Otherwise read the index at `publish.thumbnails.portraits` relative to the channel root,
choose an appropriate expression and use the file relative to the index. Record its name in the episode
spec. Never run candidate cleanup on the shared library. Add photos to it only when requested.
If neither source is available or the owner wants a new frame, use the timestamp workflow below.

`P` is the tools folder: `../../tools` relative to the **resolved directory containing this SKILL.md**, following symlinks. Use an absolute path. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type. Run from the video folder
(`content/YYYY-MM-<slug>/`). `python3 "$P"/channel.py show --json` gives the facecam box and the grab settings
(`publish.thumbnails.headshot`: frames a second and seconds; three and fifteen unless the profile says otherwise).

## Steps

### 1. Ask for the moment

When the draft goes to the owner for review, ask in the same message, so they look for it while they watch:

> While you watch, note a time where you like how you look: facing the camera, a smile or a clear reaction.
> Give me the timestamp from the player (for example 1:23) and I will pull fifteen seconds of frames from there
> for you to choose from.

Say which file the time should be read from (the rough cut they are reviewing). If the camera fills the frame
only for part of the video (the facecam note in the profile and the project README say when), tell them that
stretch gives the sharpest picture.

If they approve the draft without giving a time, ask once more before publishing. If they would rather you
proposed a moment, propose two or three timestamps from stretches where the camera fills the frame and let
them pick one; the choice of frame is still theirs.

### 2. Grab

```sh
python3 "$P"/headshots.py grab rough-cut-vN.mp4 1:23 thumbnails                     # the camera fills the frame at that time
python3 "$P"/headshots.py grab rough-cut-vN.mp4 1:23 thumbnails --crop X:Y:W:H      # it is in its corner: the facecam box
```

Look at one frame from that time first to see which of the two applies. The frames come from the draft, which
was cut from the blurred copy, so nothing personal can come back with them.

It writes `thumbnails/face-01.jpg` onwards and `thumbnails/sheet.jpg`, every candidate numbered with its
time. Look at the sheet yourself before sending it: if most frames are mid-word or blurred by movement, say
so and suggest moving the time a few seconds. Then give the owner the sheet's path and ask for a number. You
may say which two or three you would look at and why; they pick.

A new timestamp replaces the set: grabbing again deletes the earlier candidates.

### 3. Pick

```sh
python3 "$P"/headshots.py pick thumbnails 12 --square SIZE:X:Y
```

`--square` is the side and top-left corner of a square in the frame with the head centred and some shoulder;
read it off the chosen frame. It keeps two files, `thumbnails/headshot.jpg` (the square the thumbnail uses)
and `thumbnails/headshot-frame.jpg` (the whole frame, in case the crop needs changing), and **deletes every
other candidate and the sheet**. Check the square: whole head, nothing cut at the chin or hair, eyes in the
upper half.

### 4. Hand on

Note the time and candidate number in the project README. Return the selected path to
the calling workflow. Start `publish` only for a requested release of an approved cut.

## Rules

- **One set of candidates at a time, and none after the choice.** Forty-five frames per attempt add up; they
  are deleted by `grab` (the earlier set) and `pick` (the rest). Never keep "spares".
- A different face later ("use another picture") is a new run of this skill from step 1 or 2, then the
  thumbnails are made again and the old ones deleted.
- No face on the thumbnails (`publish.thumbnails.face` false): skip this skill.
