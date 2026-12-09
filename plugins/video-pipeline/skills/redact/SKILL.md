---
name: redact
description: Find and blur personal details in a screen recording before anything is cut or published - reads the on-screen text of the whole recording, searches it for the owner's privacy list and for anything else that looks personal, blurs it in one working copy, and proves the result. Use when the user says redact, blur, hide or mask something, says something leaked or "my email is showing", when a recording shows an e-mail address, a home address, account details or keys, and before the first cut of any screen recording (the draft skill calls on it).
argument-hint: "[recording or video folder] [what to hide]"
---

# Hide personal details in a recording

Blur once, in one working copy of the recording, and cut everything from that copy. Then a restored line, a
re-used clip, a thumbnail or a Short cannot bring a detail back.

`P` is the tools folder: `${CLAUDE_SKILL_DIR}/../../tools`. Start with the profile:

```sh
python3 $P/channel.py show          # run in the project folder; stops if setup has not been done
```

It prints the `hide` and `ask` patterns and the facecam box. With no `channel.json`, run the `setup` skill first.
Run the commands from the video folder (`content/YYYY-MM-<slug>/`): the box list lives in its `edit/` folder,
the text dumps and the working copy in `work/`.
The project's `README.md` lists what earlier videos in the project had to cover.

## Who does what

All of this skill is `bulk` work (the `agents` row of `channel.py show`; the rules are in `delegation.md`,
whose path is on that row): much tool output to read, and a tool proves every result. One agent runs steps 1
to 7 and sends back the boxes it made, each scan's numbers with its control, and the decisions for the owner
with a time and a still's path each. It does not settle an `ask` match and does not write the project
`README.md`; the session that talks to the owner does both, and runs the last search of step 6 itself on any
file about to be shown or published.

## Steps

### 1. Read the screen

```sh
python3 $P/screen_text.py read recording.mp4 work/screen-text.json --ignore X:Y:W:H[@FROM-TO]
```

`--ignore` is the facecam box (`X:Y:W:H` from the profile), with a time range if the camera fills the frame for
part of the recording. Add `--lang` when the screen is not in English (`recording.screen_language` in the
profile, tesseract's code; `channel.py check --deep` tells you whether its data is installed). Three frames a second over twenty minutes takes about a minute. The dump is kept: every
later search runs on it without reading the video again.

### 2. Search wider than what was named

```sh
python3 $P/screen_text.py find work/screen-text.json --pattern '<each hide pattern>' --pattern '<each ask pattern>'
python3 $P/screen_text.py find work/screen-text.json --pattern '@' --pattern '<things shaped like keys, phone numbers, postcodes>'
python3 $P/screen_text.py show work/screen-text.json --from T --to T --positions      # what else is on screen there
```

The owner names what they noticed; the recording usually has more. Look where details hide: profile menus,
sign-in windows, address-bar dropdowns and their suggestions, shop headers that print a delivery address, file
paths with a user folder, bookmarks, chat sidebars, terminal prompts.

- A `hide` match is blurred.
- An `ask` match, or anything personal that is on neither list, is not yours to decide. Blur it in the working
  copy (a blur can be removed; a published detail cannot), list it as a decision for the owner with its time
  and a still, and add it to the profile under the heading they choose.
- `fine_to_show` items are left alone and listed under "not covered" in the project README.

### 3. Prove the search can see

Run `find ... --expect-hits` on the untouched recording for each `hide` pattern. If a detail the owner says is
there is not found, the search is blind (wrong pattern, text too small) and a clean result later means nothing.
When a detail is not in the recording at all, prove the reader works with a phrase that certainly is on screen,
and say how many samples read it.

### 4. Boxes, then the working copy

```sh
python3 $P/screen_text.py boxes work/screen-text.json -o edit/mask-boxes.json --pattern '...' --cover line
python3 $P/mask.py recording.mp4 edit/mask-boxes.json work/source-masked.mp4
```

`edit/mask-boxes.json` is a list of `{"from", "to", "x", "y", "w", "h", "what"}` in seconds and pixels of the
recording; edit it by hand where a box should be wider or last longer. Cover a whole dropdown for as long as it
is open, and make a box as tall as the detail's travel where the page scrolls.

### 5. Read densely where it matters

`find` prints a command for every match seen in only a few samples. Run those, and also re-read at 30 frames a
second around the start and end of each box and wherever a menu or dropdown opens:

```sh
python3 $P/screen_text.py read work/source-masked.mp4 work/dense.json --fps 30 --start 739 --end 743
python3 $P/screen_text.py find work/dense.json --pattern '...'        # 0 stretches
```

### 6. Prove the copy, and later the cut

Read `work/source-masked.mp4` in full and search it with every pattern: nothing found, and the control phrase
found. Run the same on every finished file made from it (the cut, the published copy, the Short, at `--fps 6`
for a Short). Look at a still of each blurred place yourself: the blur covers the detail and nothing reads
through at the edges.

### 7. Write it down

In the project `README.md`: what is blurred and from when to when, what was searched for and found nowhere,
what is on screen and not covered, and the line "always cut from `work/source-masked.mp4`". Tell the owner what
was found beyond what they named and what they have to decide.

## Problems seen before

- **Blur with `mask.py` only.** It blurs in RGB; blurring a box under about 32 px tall in YUV leaves green streaks.
- **Three frames a second misses short things.** A search suggestion on screen for under half a second was
  missed by the scan of the recording and caught in the cut by luck of timing. Step 5 is not optional.
- **Small light-on-dark text** is read only because `read` inverts and doubles each frame. If a control phrase
  in that style is not found, raise the scale before trusting anything.
- **Text recognition misreads a word now and then** while it stays on screen; `find` joins a stretch across such
  samples (`--gap`). A pattern that is too exact misses them: match a fragment.
- **Do not blur a finished file.** Fix the boxes, make the working copy again, and render again from it.
- **Nothing the owner has not approved goes to an outside service**: stills of unblurred frames stay on the machine.
