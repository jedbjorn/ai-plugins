# Notes from past edits

What each run taught, in the order it was learned. The draft, redact and publish skills carry the rules that came
out of these; this file keeps the cases behind them.

## What was learned on the dry run

- Reading the transcript (7,100 words) plus four contact sheets was enough to plan the whole edit.
- Whisper's word times drift by up to 0.4 s around pauses. Snapping cuts to quiet instants fixes most of
  them; the rest need step 4. A forced aligner would be the proper fix and is the main thing to try next.
- Whisper spells names its own way (Qwen came out "Quinn", Kimi "Kimmy", Sol "Soul"). Phrases in the paper
  edit must use the transcript's spelling, and captions will need a glossary pass.
- Screen recordings with silent audio tracks exist: check each track's level before transcribing.
- faster-whisper's own audio decoding broke on a PyAV version mismatch, so transcribe.py reads the WAV itself.
- When the logs carry timestamps, moments in other recordings can be found by subtraction (event time minus
  the recording's creation time) instead of by watching. That part is project-specific and lives with the project.
- For a short, the long video's cold open is the template: one verdict per subject, in the speaker's own words.
  A 39-minute commentary gave a 44-second ranking without recording anything new.
- Whisper can put a word 0.3 s early when it follows a pause ("overall" was timed across the silence before it),
  so a cut snapped to that time lands mid-word. The re-transcription check caught both cases; pin with `start_at`.
- Still frames with a slow drift beat live screen footage for a short: no surprise view changes, and the frame
  can be picked to avoid tooltips and hover highlights. ffmpeg's zoompan moves in whole pixels and shudders on
  slow drifts; vertical.py uses the perspective filter, which samples between pixels.
- A landscape screen recording crops to vertical at about 1.5x enlargement (a 712 px wide window of a 1080p
  viewport), which stays sharp. The facecam corner is too small to enlarge; keep it as an inset.

## What was learned on the second run (a 41-minute single take, reordered)

- The paper edit can reorder as well as trim. Reading the transcript against the speaker's own outline showed the
  take was recorded out of order; moving three blocks needed no new lines, because the hand-over sentences were in
  the recording, attached to other places. Look for them ("that brings us to", "another thing I talked about").
- When personal details are on screen, blur them in one working copy of the recording and cut everything from
  that, so a restored line or a re-used clip cannot bring them back. Then search the copy and the cut by text
  recognition (invert and double the frame first: small light-on-dark text is otherwise missed), and run the same
  search on the original to prove it can find them. Address-bar dropdowns and profile menus are where they hide.
- A word that follows a long silence can be timed at the start of the silence (30 s early here), so a keep that
  starts on it carries the whole pause. `resolve` shows it as a keep far longer than its text; pin `start_at`.
- A contact sheet with the time burnt into each frame (`drawtext=text='%{pts\:hms}'`) is worth the extra filter.
- Slow speech while typing ("how many ... typed ... pages is") cuts well as two or three short keeps.

## What was learned on the third run (four clips, a 21-minute product demo)

- A take recorded as several clips is joined first without re-encoding (`ffmpeg -f concat -safe 0 -i list.txt -map 0:v:0
  -map 0:a:0 -c copy`), so the transcript, the paper edit, the overlays and the mask boxes share one clock.
- Search for more than the detail the owner named. Asked to hide an e-mail address (which was not in the recording), the
  text dump showed a shop printing the delivery town and postcode in its header for six minutes. Grep the dump for an
  `@`, for place names and for anything shaped like a key.
- One frame a second misses short things. A search suggestion naming the town was on screen for under half a second in an
  address-bar dropdown; the scan of the recording missed it and the scan of the cut caught it by luck of timing. Sample
  densely wherever menus and dropdowns open, and cover a whole dropdown for as long as it is open.
- When the detail is not in the recording at all, `--expect-hits` has nothing to find. Prove the reader works with a
  pattern that is certainly on screen (here the user name in the address bar: 1,033 of 1,257 frames).
- A contact sheet's burnt-in time is the time of the output frame if `drawtext` comes after `fps`, and can be 7 seconds
  off at one frame per 15 seconds. Put `drawtext` before `fps`, or take times from the transcript and the text dump.
- Whisper splits hyphenated words ("plug -in"); write them as two words in a paper-edit phrase, or `to` ends a word early.
- A demo that is mostly continuous talk has few pauses to remove (9 seconds in 16 minutes here). Say so, and list the
  stretches of content that could go, with their lengths, instead of promising a tighter cut.
- When `verify_cut.py` flags a cut and `inspect` shows no quiet gap, draw the loudness around it (40 ms steps) to find the
  dip between words, or move the cut to the nearest real silence and drop the word.
- Whisper can place a word that follows a long silence more than a second early (an "oh" at 896.3 that is spoken at
  897.8). If a re-transcription hears a word the cut list does not expect, test by transcribing from two or three
  start points a few hundredths apart.
- Releasing a cut is its own pass with its own checks: the `publish` skill.

## What was learned on the fourth run (a 26-minute take plus a 3-minute add-on, an internet montage, 24 b-roll items)

- A recording can arrive with every audio track silent (the microphone was not captured). Measure the peak of each
  track as soon as a clip lands, and say so before any other work; the owner re-recorded in minutes.
- An add-on take recorded later is joined after the main one like any multi-clip take; transcribing it alone and
  shifting its word times by the first clip's length onto the joined clock spares a second full transcription.
- The camera corner shrank part-way through the take (485 px wide to 407 px at about 9 minutes), so one facecam box
  restored the wrong size over late b-roll. `overlay.py` now takes a box per overlay.
- An inserted clip with its own speech (a montage) is always flagged by the cut check as a "leak"; that flag is
  expected and cannot be pinned away.
- Montage sources: plan times read from captions were off by up to 1.5 s; re-time each window from a word-level
  transcript of the downloaded seconds. Download only the window (`--download-sections`), never the whole video.
- `screen_text.py audit` on a vertical Short crashed on the profile's facecam-ignore box (it lies outside a 1080-wide
  frame); the scan was run with a dummy `--ignore 0:0:2:2`. Fixed in 0.6.1: ignore boxes are clipped to the frame
  and one wholly outside it is dropped with a note.
- The mouse pointer can sit on the same box for a whole slide; a thumbnail still then needs the pointer painted out.
