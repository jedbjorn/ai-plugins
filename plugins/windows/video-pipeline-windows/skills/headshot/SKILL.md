---
name: headshot
description: The step between draft and publish - get the presenter's headshot for the thumbnail from a moment the owner picks. The owner watches the draft and gives a timestamp; this grabs three frames a second for fifteen seconds from there, shows them numbered on one sheet, keeps the one the owner chooses and deletes the rest. Use every time a draft is done and before publish, when the user gives a timestamp for the thumbnail photo, says "headshot", "face for the thumbnail", "grab frames at 1:23", "use number 12", or asks for a different face on a thumbnail.
argument-hint: "[timestamp in the draft, or the number of the candidate to keep]"
---

# The headshot for the thumbnail

```
draft done  ->  owner watches it and gives a timestamp  ->  candidates on one sheet  ->  owner picks a number
            ->  that one is kept, the rest are deleted   ->  publish makes the thumbnails with it
```

This happens for every video whose thumbnails carry a face (`publish.thumbnails.face` in the profile). The
owner chooses their own picture. Do not choose it for them and do not go looking for a moment yourself: ask.

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type. Run from the video folder
(`content/YYYY-MM-<slug>/`). `python "$P"/channel.py show` gives the facecam box and the grab settings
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
python "$P"/headshots.py grab rough-cut-vN.mp4 1:23 thumbnails                     # the camera fills the frame at that time
python "$P"/headshots.py grab rough-cut-vN.mp4 1:23 thumbnails --crop X:Y:W:H      # it is in its corner: the facecam box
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
python "$P"/headshots.py pick thumbnails 12 --square SIZE:X:Y
```

`--square` is the side and top-left corner of a square in the frame with the head centred and some shoulder;
read it off the chosen frame. It keeps two files, `thumbnails/headshot.jpg` (the square the thumbnail uses)
and `thumbnails/headshot-frame.jpg` (the whole frame, in case the crop needs changing), and **deletes every
other candidate and the sheet**. Check the square: whole head, nothing cut at the chin or hair, eyes in the
upper half.

### 4. Hand on

Note the choice in the project README (the time and the candidate number) and go on to the `publish` skill,
which uses `thumbnails/headshot.jpg` for all the thumbnail options.

## Rules

- **One set of candidates at a time, and none after the choice.** Forty-five frames per attempt add up; they
  are deleted by `grab` (the earlier set) and `pick` (the rest). Never keep "spares".
- A different face later ("use another picture") is a new run of this skill from step 1 or 2, then the
  thumbnails are made again and the old ones deleted.
- No face on the thumbnails (`publish.thumbnails.face` false): skip this skill.
