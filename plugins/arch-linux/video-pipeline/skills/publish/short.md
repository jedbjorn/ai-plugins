# Building the Short (publish, step 6)

For whoever builds it. The beats are decided already and written in the Short's `edit/reel.json`: the lines
said, the captions, the labels, the closing card. This file is how to turn that into the finished files. Change
no beat and no wording; if a line cannot be cut cleanly or a caption does not fit, say so and send it back.

`P` is the package's `tools` folder, two levels above this file's folder (`../../tools`).
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type.
`python3 "$P"/channel.py show` prints the brand file (`$B`) and the facecam box. Run from the Short's folder
(`content/YYYY-MM-<slug>-short/`). Paths inside `edit/reel.json` are relative to that folder, not to `edit/`:
`source` is the **blurred working copy** of the recording, `transcript` and `audio` are the long video's,
`facecam` and `avoid` come from the profile's facecam box. The format is at the top of `vertical.py`.

## Steps

1. **Crops.** For each moment to show, a gridded still, and read the crop's centre off it:

   ```sh
   python3 "$P"/frames.py still <working copy> 12:34 work/still-1.jpg --grid 200      # coordinates are source pixels
   ```

   Fill the crops into `edit/reel.json`.

2. **Render.** Use the channel audio settings and carry over any episode cleanup, marked
   breaths or loudness overrides from the project README. Check and report the encoded levels.

   ```sh
   python3 "$P"/vertical.py edit/reel.json work/<slug>-short.mp4 --brand "$B" --workdir work      # add --guides for a first look at where phone UI covers the frame
   ```

3. **Look at one sheet of it:** each label readable, captions clear of the picture's key content, the facecam
   not over the subject.

   ```sh
   python3 "$P"/audio.py analyze work/<slug>-short.mp4
   python3 "$P"/frames.py sheet work/<slug>-short.mp4 work/sheet-short.jpg --count 12 --cols 6 --black
   ```

4. **Check the speech.** Extract the audio, transcribe it, and compare with what was meant:

   ```sh
   ffmpeg -hide_banner -loglevel error -y -i work/<slug>-short.mp4 -ac 1 -ar 16000 work/short.wav
   source_wav=$(python3 -c 'import json; print(json.load(open("edit/reel.json"))["audio"])')
   python3 "$P"/cutlist.py joins work/<slug>-short.mp4.resolved.json "$source_wav" work/short.wav
   uv run --python 3.12 --with faster-whisper "$P"/transcribe.py work/short.wav work/verify
   python3 "$P"/verify_cut.py work/<slug>-short.mp4.resolved.json work/verify/transcript.json
   ```

   Follow [Listen to the joins](../draft/cut.md#listen-to-the-joins) on the full Short, even if the
   words match. Pin a correction on its `say` entry. Render again and refresh the WAV and checks.
   A beat's `pad` adds silence and cannot restore a clipped word.

5. **Check the screen** for personal details. The answer is the `RESULT` line: `CLEAN`, with the control found.

   ```sh
   python3 "$P"/screen_text.py audit work/<slug>-short.mp4 --expect clean --fps 6 --workdir work
   ```

6. **Cover:** `vertical.py edit/reel.json ... --only 1 --no-captions`, then one frame from it as `cover.jpg`.

7. **Copy** the Short and the cover to `published/YYYY-MM-<slug>-short/`.

## Send back

The files; the length; the verify line and how many cuts were pinned; the audit's `RESULT` line; anything that
could not be cut cleanly or did not fit.

## Problems seen before

- **A caption's word count must equal the spoken words** of its `say` line; `vertical.py` stops otherwise. If a
  word should be in the caption, put it in the `from` phrase.
- **Whisper mistimes a word that follows a long silence** (an "oh" placed 1.5 s early). When `verify_cut.py`
  reports a leaked or clipped word and `cutlist.py inspect` shows no quiet gap, print the loudness of the
  audio in 20 to 40 ms steps around the cut, find the dip between words, and pin `start_at`/`end_at` there. A
  stray word at the very start of the Short can be confirmed by transcribing from two or three later start
  points.
- **A crop that leaves the frame** stops the render with the offending numbers; move its centre.
- Long renders run in the background; the stills and the cover's spec can be prepared meanwhile.
