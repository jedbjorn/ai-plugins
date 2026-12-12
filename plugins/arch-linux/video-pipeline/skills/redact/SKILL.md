---
name: redact
description: Find and blur personal details in a screen recording before anything is cut or published - reads the on-screen text of the whole recording, searches it for the owner's privacy list and for anything else that looks personal, blurs it in one working copy, and proves the result. Use when the user says redact, blur, hide or mask something, says something leaked or "my email is showing", when a recording shows an e-mail address, a home address, account details or keys, and before the first cut of any screen recording (the draft skill calls on it).
---

# Hide personal details in a recording

Blur once, in one working copy of the recording, and cut everything from that copy. Then a restored line, a
re-used clip, a thumbnail or a Short cannot bring a detail back.

`P` is the tools folder: `../../tools` relative to the **resolved directory containing this SKILL.md**, following symlinks. Use an absolute path. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type. Start with the profile:

```sh
python3 "$P"/channel.py show          # run in the project folder; stops if setup has not been done
```

It prints the `hide` and `ask` patterns and the facecam box. With no `channel.json`, run the `setup` skill first.
Run the commands from the video folder (`content/YYYY-MM-<slug>/`): the box list lives in its `edit/` folder,
the text dumps and the working copy in `work/`.
The project's `README.md` lists what earlier videos in the project had to cover.

## Who does what

Run all steps here unless the runtime permits delegation. For delegated work, use the
`bulk` tier (the `agents` row of `channel.py show`; the rules are in `delegation.md`,
whose path is on that row): much tool output to read, and a tool proves every result. One agent runs steps 1
to 7 and sends back the boxes it made, each scan's numbers with its control, and the decisions for the owner
with a time and a still's path each. It does not settle an `ask` match and does not write the project
`README.md`; the session that talks to the owner does both, and runs step 6's audit itself on any
file about to be shown or published.

## Steps

### 1. Read and search

```sh
python3 "$P"/screen_text.py audit recording.mp4 --wide --workdir work
```

One command does the search. It takes the `hide` and `ask` patterns, the facecam box and the screen's language
from the profile; reads the text on screen three times a second (about a minute for twenty minutes; the dump
is kept in `work/` and used again); searches it; proves the reader can see by finding a control phrase that
is certainly on screen; and reads again at 30 frames a second around every match seen in only a few samples.
It prints times and counts. The matched text, with its boxes, is in the listing it names in `work/`.

- `--ignore X:Y:W:H@FROM-TO` when the camera fills the frame for part of the recording.
- `--pattern` for anything the owner or the project `README.md` names that is not in the profile.

### 2. Look wider than what was named

The owner names what they noticed; the recording usually has more. The `wide` lines count things shaped like a
personal detail (an `@`, a key, a phone number, a path with a user folder). Look at each, and look where
details hide: profile menus, sign-in windows, address-bar dropdowns and their suggestions, shop headers that
print a delivery address, file paths with a user folder, bookmarks, chat sidebars, terminal prompts.

```sh
python3 "$P"/screen_text.py show work/<the dump> --from T --to T --positions      # what else is on screen there
```

- A `hide` match is blurred.
- An `ask` match, or anything personal that is on neither list, is not yours to decide. Blur it in the working
  copy (a blur can be removed; a published detail cannot), list it as a decision for the owner with its time
  and a still, and add it to the profile under the heading they choose.
- `fine_to_show` items are left alone and listed under "not covered" in the project README.

### 3. Prove the search can see

The audit's `control` line is the proof that the reader works. Two more things to check on it:

- A `hide` pattern marked `not found` that the owner says is in the recording means the search is blind for
  it (wrong pattern, text too small): fix the pattern, or the scale, before trusting anything.
- The control should look like the detail. If the detail is small light-on-dark text, give a control in that
  style with `--control 'a phrase on screen'` and say how many samples read it.

### 4. Boxes, then the working copy

```sh
python3 "$P"/screen_text.py boxes work/<the dump> work/dense/*.json -o edit/mask-boxes.json --pattern '...' --cover line
python3 "$P"/mask.py recording.mp4 edit/mask-boxes.json work/source-masked.mp4
```

`boxes` takes the full dump and the dense ones together. `edit/mask-boxes.json` is a list of
`{"from", "to", "x", "y", "w", "h", "what"}` in seconds and pixels of the recording; edit it by hand where a
box should be wider or last longer. Cover a whole dropdown for as long as it is open, and make a box as tall
as the detail's travel where the page scrolls.

### 5. Prove the copy

```sh
python3 "$P"/screen_text.py audit work/source-masked.mp4 --expect clean --boxes edit/mask-boxes.json --workdir work
python3 "$P"/frames.py boxes work/source-masked.mp4 edit/mask-boxes.json work/box-checks
```

The audit reads the copy in full, searches it with every pattern, and with `--boxes` reads again at 30 frames
a second around the start and the end of every box, where a detail shows for a few frames before a blur
begins. Its last line must be `RESULT    CLEAN`, with the control found.

Then look at the box pages (each box on one line, at three moments): each blur covers its detail and nothing
reads through at the edges. A `small` line names a box shown too small to judge, with the command for a
full-size look at it. After any change to the boxes, make the copy again and run this step again.

### 6. Later, every finished file

Run the audit with `--expect clean` on every finished file made from the copy: the cut, the published copy,
the Short (`--fps 6` for a Short). `CLEAN`, with the control found, each time.

### 7. Write it down

In the project `README.md`: what is blurred and from when to when, what was searched for and found nowhere,
what is on screen and not covered, and the line "always cut from `work/source-masked.mp4`". Tell the owner what
was found beyond what they named and what they have to decide.

## Problems seen before

- **Blur with `mask.py` only.** It blurs in RGB; blurring a box under about 32 px tall in YUV leaves green streaks.
- **Three frames a second misses short things.** A search suggestion on screen for under half a second was
  missed by the scan of the recording and caught in the cut by luck of timing. The audit's dense re-reads are
  there for this: do not pass `--no-dense`, and give `--boxes` in step 5.
- **Small light-on-dark text** is read only because the reader inverts and doubles each frame. If a control
  phrase in that style is not found, raise the scale before trusting anything.
- **Text recognition misreads a word now and then** while it stays on screen; the search joins a stretch across
  such samples. A pattern that is too exact misses them: match a fragment.
- **Do not blur a finished file.** Fix the boxes, make the working copy again, and render again from it.
- **Nothing the owner has not approved goes to an outside service**: stills of unblurred frames stay on the machine.
