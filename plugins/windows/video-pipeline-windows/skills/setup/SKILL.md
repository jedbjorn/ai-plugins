---
name: setup
description: First-run setup and onboarding for the video pipeline - checks the programs it needs, builds the owner's brand kit (colours, fonts, mark, thumbnail layout, card timing), records how they record and publish and what must stay off screen in channel.json, shows a specimen sheet of every graphic in their look until they approve it, and creates the folder structure for their first project. Use when there is no channel.json, when someone is new to the pipeline or says "set this up", "onboard me", "configure", when another pipeline skill says setup is needed, or when the user wants to change their brand, privacy list or publishing defaults.
argument-hint: "[folder to set up] [what to change: brand | recording | privacy | publishing]"
---

# Set up the video pipeline for one person

The pipeline makes videos in its owner's style because two files say what that style is. This skill writes them
with the owner, and proves the look with pictures before any video exists.

```
<workspace>/                the folder that holds the video projects
    channel.json            the profile: who, how they record, what must not be on screen, how they publish
    brand/
        brand.json          the look: palette, roles, fonts, mark, type habits, card timing, thumbnail layout
        fonts/  logo/  fonts.conf
        specimen/           one of each graphic drawn in this look
    <project>/              one folder per subject; footage moves through it left to right:
        source/   ->   content/YYYY-MM-<slug>/   ->   published/YYYY-MM-<slug>/
        raw footage    the draft (draft skill)        what goes online (publish skill)
```

`P` below is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first.
Paths here can hold spaces (a folder named "Content Creation"): set it quoted, `P="…/tools"`, and keep the
quotes around `"$P"`, `"$B"` and every path you type.

## How to run it

- **Nothing in the starter files is a decision.** They are placeholders. A value goes into either file only
  when the owner gave it, or saw it and agreed. Where they have no view yet, keep the starter value and say so
  in the summary at the end.
- **Read before asking.** A website, an old thumbnail, a sample recording and two old descriptions answer most
  questions better than a form. Ask for those first.
- **Ask in short rounds**, three or four questions each, with a recommended answer where there is one. Do the
  work each round allows before the next.
- **Show the look, do not describe it.** Every brand choice is drawn in the specimen and seen by the owner.
- **Keep their words.** When the owner states a preference, record it with the date under `notes` in the file
  it belongs to. Later sessions read the files, not this conversation.
- Nothing personal leaves the machine. Reading the owner's own public site, when they gave its address, is fine.
  Font files may be downloaded from a public font library; say which and from where.

## Steps

### 0. Already set up?

```sh
python "$P"/channel.py show --dir <folder>
```

If it prints a profile, this is a change, not a first run: show what is set, ask what they want different, and
go to that step only. If it says there is no `channel.json`, carry on.

### 1. Programs

```sh
python "$P"/channel.py check            # are the programs there
python "$P"/channel.py check --deep     # and do speech and screen reading actually work on this machine
```

For each one missing, give the install command the check prints (winget, or pacman in MSYS2 for `rsvg-convert`
and `fc-match`) and what does not work without it; a new terminal is needed before the PATH sees it. Install
only with the owner's go-ahead. Run the tools with `python`: on Windows `python3` only opens the Microsoft Store. Two of them do the pipeline's reading and deserve a sentence each to the owner:

- **Speech to text (Whisper).** `transcribe.py` runs faster-whisper through `uv`, on the CPU, with nothing to
  install by hand. The first transcription downloads the model into the Hugging Face cache in the home folder
  (about 1.6 GB for `large-v3-turbo`, the default; `small` is about 0.5 GB and less accurate), once for all
  projects. Everything runs on their machine; no audio is sent anywhere. The model is `recording.transcribe.model`
  in the profile and the spoken language is `channel.language`.
- **Reading the screen (OCR).** `screen_text.py` reads on-screen text with `tesseract` to find personal details
  and to prove they are gone. It needs the language data for the language of their screen
  (`recording.screen_language`, tesseract's code: `eng`, `fra`, `deu`; `tesseract --list-langs` shows what is
  installed). `check --deep` writes a line of small light-on-dark text into a clip and reads it back, which is
  the case that matters for screen recordings.

`check --deep` says whether the model is already downloaded. The real test of Whisper comes in step 6, on
their own voice.

Two programs are listed as optional (`ok` or `absent`, never `MISSING`): `yt-dlp` and a Chromium-family
browser (Chrome, Chromium or Edge; Edge comes with Windows and is found in its install folder). Only the `clips` skill uses them, to fetch other people's clips and screenshots
of pages. Leave them until the owner wants that.

### 2. Where

The workspace is the folder that will hold the projects (the current folder unless they say otherwise).

```sh
python "$P"/channel.py init <workspace>      # writes channel.json and brand/ from the starters; never overwrites
```

### 3. Who (round one)

Channel name; the presenter's name as it should appear; one line on what the channel covers; language spoken
(the pipeline is English only for now: if they record in another language or their screen is in one, say that
it has not been run that way before going on);
a site if there is one; where the videos go (YouTube, Shorts, others). These fill `channel` and
`publish.platforms`.

### 4. The look

Find it in this order:

1. **A site or a brand guide.** Read the stylesheet for the colours and font families actually used, and the
   favicon or logo for the mark. Record where each value came from in `taken_from`.
2. **Things they have made**: thumbnails, a channel banner, slides. Read the palette off the images and name
   the typefaces if they can be identified; otherwise ask.
3. **Nothing yet.** Draw three directions that differ in kind, not in shade (for example: dark with a serif
   and one cool accent; light with a heavy sans and one warm accent; high-contrast black and yellow with
   condensed capitals), render a specimen of each (step 5) and let them choose or mix.

Then write `brand/brand.json`:

| Key | What it decides |
|---|---|
| `name` | The wordmark text on cards and labels. |
| `colors` | The palette, under the brand's own names (`cream`, `rust`, …). Any number. |
| `roles` | Which palette colour does which job. A value is a palette name or a `#hex`. `background` and `text` are the card and its type; `accent` is rules, slashes and glows; `highlight` is emphasised words; `surface` sits behind pictures; `thumbnail_headline` is the big thumbnail type; `caption`, `caption_edge` and `caption_highlight` are the Short's captions, their outline and their emphasised words (they sit over footage: white on near-black with a light highlight is the safe choice for a light brand). |
| `fonts` | Font family for `display` (headlines), `body` (thumbnail headlines, captions) and `label` (small labels). Put the font files in `brand/fonts/`; `fonts.conf` makes them visible without installing. Check the licence allows it. Generic names (`serif`, `sans-serif`, `monospace`) work everywhere. |
| `mark` | Path to the logo mark as an SVG with a 32x32 viewBox, or `null` for the name alone. |
| `type.label_case` | `upper` or `as-written`. |
| `type.label_lead` | `slash` draws an accent slash before small labels; `none` does not. |
| `type.separator` | The character between facts in a label (`/`, `·`, `|`). |
| `type.emphasis` | `italic` or `plain`: how highlighted lines and words are set, besides their colour. |
| `cards.title_seconds`, `cards.chapter_seconds` | How long title and chapter cards stay up. |
| `cards.sound` | `none`, or `swell` for the built-in sound under an inserted title card. |
| `thumbnail.layout` | `card` (headline, a tilted picture, a face in a circle), `hero` (one picture full width), `series` (a grid) or `versus` (two pictures, one line). The layout every thumbnail uses unless a video needs another. |
| `thumbnail.tilt`, `.headline_font`, `.headline_weight` | Lean of the card in degrees; which of the three fonts the headline uses and how heavy. |
| `style` | A few sentences on the brand, for whoever writes on-screen text later. |
| `notes` | The owner's own words on choices they made, with dates. |

### 5. The specimen

```sh
python "$P"/channel.py specimen <workspace>/brand/brand.json <workspace>/brand/specimen
```

It draws the palette and type, a title card, a chapter card, a lower third with a callout, a thumbnail in the
brand's layout, a Short's beat and its closing card, with stand-in pictures, and joins them as `specimen.png`.
It also prints `PROBLEM` lines for a font that is not found or a pair of colours too close to read. Headlines on
cards shrink to fit when a typeface is wide; thumbnail headlines do not, so keep those short.

Look at every file yourself first, at full size. Fix what is wrong before the owner sees it: text that runs off
or under something, a headline that cannot be read at thumbnail size, a missing font replaced by a default.
Then show the owner `specimen.png` and ask about what they are looking at, piece by piece: the thumbnail layout,
how emphasis is set, the labels, how long the cards stay and whether they want any sound. Revise the file and
draw it again until they say it is theirs. "Fine" on the first look is not that; ask what they would change.

### 6. How they record (round two)

Ask for one typical recording, then read it instead of asking:

- Use the [audio skill](../audio/SKILL.md) to scan the sample for size, frame rate, duplicate
  or silent tracks and preview any requested cleanup. Put the confirmed microphone's number
  in `recording.audio_track`. Explain the YouTube default of −14 LUFS and
  −1.5 dBTP. Leave `audio.cleanup` off unless the owner wants it as a standing preference.
- A few frames across the recording to see whether the presenter's camera is in the picture and where.
  `recording.facecam.box` is `[x, y, w, h]`; note in `facecam.note` if it moves or fills the frame at times.
  No camera: `"facecam": null`, and `publish.thumbnails.face` is `false` unless they supply a portrait.
- Names, products and jargon they say often go in `recording.glossary` (it is given to the transcriber).
- With their go-ahead for the model download, transcribe the first minute of the sample (`draft` skill, step 2)
  and read it back to them. It proves Whisper works here and shows how it spells their names: start
  `recording.mishearings` with what it got wrong. Delete the test audio and transcript afterwards.

### 7. What must not be on screen (round three)

Ask what would be a problem if a viewer paused on it: e-mail addresses, a home address or town, a phone number,
client or employer names, account numbers, keys and tokens. Sort the answers into:

- `privacy.hide`: always blurred. Each has `what` and a `pattern`, a regular expression matched against the
  text read off the screen, without case. Text recognition drops and adds spaces, so write
  `gmail\s*\.\s*com`, not `gmail.com`, and prefer a distinctive fragment to a whole address.
- `privacy.ask`: found and reported every time; the owner decides per video.
- `privacy.fine_to_show`: things an editor would otherwise stop and ask about that the owner shows on purpose.
  Ask about each of these by name, because every screen recording has them: their first name and full name,
  their user name on the sites they show (GitHub and the like), the user-folder name in file paths
  (`C:\Users\<name>`, `/home/<name>`), the machine's name, their face, their city when they say it aloud.
  Whatever they do not clear stays under `ask`.

Record each answer with the owner's words and the date (`said`). An item moves between the three lists only
when the owner says so.

### 8. How they publish (round four)

- How many thumbnails to choose from (`publish.thumbnails.options`) and whether their face is on them. If it
  is, explain the headshot step now, because it needs them every time: after each draft they give a timestamp
  where they like how they look, get about 45 frames from the next fifteen seconds on one sheet
  (`publish.thumbnails.headshot` sets the rate and length), and pick one by number.
- Tell them the housekeeping rule, since it deletes things: options they do not choose (thumbnails, headshot
  candidates, superseded cuts) are deleted when they decide, and once a release is accepted the intermediates
  are cleared. Their raw footage in `source/`, the edit in `edit/` and everything in `published/` are never
  touched.
- The voice of the descriptions. Ask for two or three they wrote and are happy with; write what they have in
  common into `publish.description.voice` in two or three sentences, and save one as
  `<workspace>/brand/description-model.txt`, naming it in `publish.description.model`. With nothing to go on,
  write the first one plainly and ask them to redline it.
- Links that go under every video (`publish.links`).
- Whether each video gets a vertical Short, and how long (`publish.short`).
- The pipeline produces files and never uploads; `publish.upload` stays `by hand`.
- Whether other people's footage may ever be used (`edit.clips`): a montage of internet clips to open a
  video, news clips and headline screenshots over the sections. The starter value is `when asked`, which means
  only on a video where they ask for it; `never` if they do not want it at all. Tell them it is their
  decision on every video, because a copyright claim on the upload is possible. The other values (montage
  length, source labels, the quiet card after the montage, credits in the upload text) are asked the first
  time it is used.
- Which models do the work (`working.agents`). Explain the two tiers in a sentence each: `design` decides what
  is kept, the order and every word a viewer reads; `bulk` runs the tools until the checks pass. Ask which
  model families they want for each, in order of preference; they may name models from more than one provider,
  and a session uses the first one available, so the last entries are fallbacks. The top models cost the most:
  an owner who wants to spend less, or has one provider only, moves a cheaper model up or takes the dearer
  one off the `design` list. Write down what they chose. Agents run at high thinking
  (`effort`), which is the package's recommendation; change it only if they ask. Ask whether the main chat
  should hand work to agents at all (`delegate`). The starter lists are examples, not a decision. The rules the skills follow are in
  `delegation.md` in the package.

### 9. The first project, and how work flows

```sh
python "$P"/channel.py show --dir <workspace>     # must end with no PROBLEM lines
python "$P"/channel.py project <name>             # source/ assets/ content/ published/ and a README to fill in
```

Ask what their first video is about and make its project folder. Then explain the flow in three lines, with
their own paths: raw footage goes into `<project>/source/` (or they point at it wherever it is and it is
copied there); the `draft` skill turns it into a draft under `<project>/content/`, where they will find a
review page and a rough cut and nothing else they need to open (`edit/` and `work/` inside it are the
pipeline's); they watch the draft, send redlines or approve it, and give a timestamp for their thumbnail
headshot (`headshot` skill); then the `publish` skill fills `<project>/published/` and they upload from there. If their footage is recorded on another machine, note where it arrives from in `recording.arrives`.

### 10. Finish

Tell the owner, briefly: where the two files are; what is set from their answers; what is still a starter value
and will be asked when it first matters; and that the next step is to point the `draft` skill at some footage. To change
anything later they can edit the files or run this skill again; after a change to the brand, draw the specimen
again and look at it.
