# video-pipeline

**Platform: Arch Linux.** This build expects a Linux system (`python3`, Linux paths for fontconfig, and ffmpeg
reading from two pipes). On Windows, install [`video-pipeline-windows`](../../windows/video-pipeline-windows)
for Claude Code. The Windows edition uses local thumbnails. Install the Arch Linux edition in Claude Code with:

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline@ai-plugins
```

Cut a long talking recording into a video from its transcript, hide personal details that are on screen, and
package the release (thumbnails, upload text with chapters, a vertical Short), in the owner's own look and
voice. On request it also opens a video with a montage of internet clips and lays news clips and headline
screenshots over the sections. It is a set of eight skills for Claude Code, Codex and ChatGPT and the command-line tools they drive.

For Codex, register the local marketplace root with `codex plugin marketplace add /path/to/marketplace`,
then use `codex plugin add video-pipeline@video-tools` for the supplied standalone catalog. ChatGPT
can use the portable plugin archive where plugin uploads are enabled. See [runtime notes](runtime.md).
The [thumbnail workflow](skills/thumbnails/SKILL.md) loads the active channel's templates and portraits.
A clean plugin installation contains no channel media.

**English only for now.** It is built and tested on recordings spoken in English with an English screen. The
profile has settings for the spoken language and the screen's language, but other languages have not been
run.

Nothing in the package belongs to one person. The look and the habits live in two files in the owner's own
folder, and the first skill writes them.

## What is in it

```
video-pipeline/
├── .claude-plugin/plugin.json
├── .codex-plugin/plugin.json
├── .app.json       Canva app for Codex
├── runtime.md      shared paths, permissions and host capabilities
├── skills/
│   ├── setup/      first run: programs, brand kit, channel profile, a specimen sheet of every graphic
│   ├── audio/      measure levels, preview speech cleanup and normalize a recording
│   ├── draft/      raw footage -> transcript -> paper edit -> verified cut -> cards and b-roll -> review page
│   │   ├── cut.md        steps 5 to 7 (the cut, the graphics, the checks), for whoever builds the draft
│   │   └── lessons.md    notes from past edits, by run
│   ├── clips/      optional: a montage of internet clips to open the video, b-roll from clips and page screenshots
│   │   └── build.md      fetching, re-timing from the words, building and placing, for whoever builds them
│   ├── redact/     read the screen's text, blur personal details in one working copy, prove it
│   ├── headshot/   reuse a portrait or select new frames
│   ├── thumbnails/  create local options and editable Canva layouts
│   └── publish/    approved cut -> published folder: video, thumbnails, upload text, Short and cover
│       ├── thumbnails.md   rendering the thumbnails
│       └── short.md        building the Short
├── delegation.md   which model does which work, and how a session hands work to agents
├── tools/          the programs the skills run; each has its usage at the top of the file
├── templates/      the starter channel.json, brand kit and project README that setup copies and then replaces
└── LICENSE         Apache 2.0
```

| Tool | What it does |
|---|---|
| `audio_scan.py` | Scan files or folders, reuse cached measurements, inspect a single file or make a cleanup comparison |
| `audio_gaps.py` | Find short sounds between transcript words and make a listening reel |
| `audio.py` | Analyze a track or process a new WAV or MP4 with local FFmpeg |
| `channel.py` | `check` the programs, `init` a workspace, `show` the profile as resolved, draw the `specimen`, make a `project` or a `video` folder |
| `kit.py` | Reads a brand file for the graphics tools: roles to colours, fonts, mark, type habits, defaults |
| `transcribe.py` | Speech to text with word times (faster-whisper on CPU) |
| `cutlist.py` | Paper edit (phrases to keep) to exact cut points, and the render; `check` does resolve, render, transcribe and verify in one call; `list` prints the cut as text; `inspect` a cut |
| `verify_cut.py` | Compares a re-transcription of the cut with what was meant |
| `overlay.py` | B-roll, chapter cards and callouts over the cut; keeps the voice and the facecam |
| `paper_edit_html.py` | The review page: what is in, what is out and why, what needs a decision |
| `clips_fetch.py` | `look` at a video's listing and captions; `fetch` only the seconds a plan asks for (yt-dlp) and screenshots of pages, into a manifest; print the `credits` |
| `clips_words.py` | Re-times each fetched clip from a word-by-word transcript of it, because caption times are rough; `pin` one by hand |
| `montage.py` | Lays a plan out on a `timeline`, `build`s the montage (clips that pile up, one sound mix, a hard cut at the end), measures a `level` |
| `broll.py` | `build`s silent b-roll clips from fetched clips and stills (lower-third labels, a slow push-in, a picture-in-picture card) into `overlays.json`; `check`s where they lie |
| `quiet_card.py` | The silent card after a montage: one line, then a second that arrives beneath it |
| `screen_text.py` | Reads on-screen text with positions; finds patterns; writes blur boxes; `audit` runs the whole search for the profile's patterns with a control and dense re-reads |
| `frames.py` | Pictures sized to be cheap to read: a `sheet` of frames with their times, a `still` with a pixel grid, each blur box cropped to itself (`boxes`) |
| `mask.py` | Blurs a list of boxes into the working copy |
| `title_card.py`, `lower_third.py`, `callout.py` | Title and chapter cards, clip labels, on-screen notes |
| `headshots.py` | `grab` three frames a second from a timestamp onto one numbered sheet; `pick` one and delete the rest |
| `thumbnail_set.py` | Channel templates, local previews and editable Canva import ZIP |
| `thumbnail.py` | 1280x720 thumbnail in one of four layouts |
| `vertical.py` | A 1080x1920 Short from the same recording and transcript, with captions |
| `tidy.py` | Lists, and with `--apply` deletes, what a video folder no longer needs |

For [speech cuts](skills/draft/cut.md#listen-to-the-joins), supply the transcript WAV with
`cutlist.py check --audio` or the Short's `audio` field. The tools look for pauses outside the
kept words and skip fades across continuous speech. The draft check and the Short's `joins`
step make an indexed listening reel of tight edits for review.

Needs `ffmpeg`, `rsvg-convert`, ImageMagick, fontconfig, Python 3.10 or newer with Pillow; `tesseract` for the
redaction checks and `uv` for transcription. `python3 tools/channel.py check` lists what is missing. The clips
skill alone also uses `yt-dlp` and a Chromium or Chrome browser; the check lists them as optional.

## Audio from raw footage

The [audio skill](skills/audio/SKILL.md) gives a listening workflow and standalone commands.
Drafts and Shorts measure the whole mix, apply one gain and limit peaks when needed.
The YouTube preset targets **−14 integrated LUFS and −1.5 dBTP** before encoding.
These are plugin defaults. Check actual loudness and peaks on the encoded file.
Existing channels inherit the defaults without editing their files.

To set defaults, add this top-level entry to `channel.json`.

```json
{"audio": {"preset": "youtube", "cleanup": "off"}}
```

Choose `noise` for steady background noise, `breaths` for quiet breaths, or `voice` for both.
Optional numeric fields are `loudness` (LUFS), `true_peak` (dBTP) and `breath_threshold` (dBFS).
Set `preset` to `off` to skip normalization. Command-line flags override the profile for a single render.
Use `--breath START END` for a specific inhale in source seconds.

### Working with many recordings

From the channel folder, set `P` to the plugin's absolute tools path. Use a separate report per collection.

```sh
python3 "$P"/audio_scan.py scan . --sources-only --report work/audio.json --limit 0 --json
python3 "$P"/audio_scan.py show work/audio.json --status ready --limit 5 --json
python3 "$P"/audio_scan.py preview work/audio.json 3 work/check-3 --cleanup voice
```

Replace 3 with an ID from the current report. The first pass decodes all audio locally.
Subsequent scans reuse unchanged files. The report stays local and contains paths, measurements
and hashes. Only the requested rows go to the model. The preview creates two short WAVs.
For breath review after transcription, see the [audio skill](skills/audio/SKILL.md).

## The two files that make it yours

Both sit in the owner's workspace, the folder that holds their video projects, not in this package.

**`channel.json`**, the profile, is what the skills read first (`channel.py show` finds it from any folder
below it): the channel and presenter, the language, where the brand file is, the facecam corner and the
microphone track, names the transcriber should know and how it mishears them, what must never be on screen
(`privacy.hide`), what to flag and ask about, how many thumbnails to offer, how descriptions should sound, the
links under every video, whether a Short is made and how long, and which models do the design and the bulk
work.

**`brand/brand.json`**, the look, is what every graphics tool takes as its first argument:

- `colors` is the brand's palette under its own names; `roles` says which colour does which job
  (`background`, `text`, `accent`, `highlight`, `surface`, `thumbnail_headline`, `caption`, `caption_edge`,
  `caption_highlight`).
  The tools only know roles.
- `fonts` names a family for `display`, `body` and `label`; `fonts.conf` makes the files in `brand/fonts/`
  visible without installing them. `mark` is an SVG, or `null`.
- `type` holds habits: labels in capitals or as written, a slash before labels or not, the separator between
  facts, emphasis in italic or plain.
- `cards` sets how long title and chapter cards stay and whether they have sound; `thumbnail` sets the fallback layout, its tilt and its headline face.

Change a value, run `python3 tools/channel.py specimen brand/brand.json brand/specimen`, and look.
The `setup` skill explains every key and builds both files with the owner.

## Canva workflow

Sign in through the host's Canva connector. The Claude plugin declares the [Canva MCP connection](https://claude.com/marketplace/connectors/canva).
The OpenAI plugin declares the Canva app. Authentication and available tools depend on the host.
A local skills-only install can use an existing connection. With Canva enabled in the channel,
prepare a new editable design and local proofs for one review. See the [creative guide](skills/thumbnails/direction.md)
and [Canva steps](skills/thumbnails/canva.md). Other channels retain their local workflow.

### Privacy

The renderer writes files locally. The import ZIP contains the page titles, text and
the supplied image files, including any embedded metadata. Review and strip sensitive
metadata before rendering. Only send approved artwork and public copy to Canva for
requested designs. Keep raw footage, transcripts and channel configuration local.
See [Canva's privacy policy](https://www.canva.com/policies/privacy-policy/).

## Installing

From the `ai-plugins` marketplace on GitHub, in a Claude Code session (skills: `/video-pipeline:setup`, `:audio`, `:draft`,
`:clips`, `:redact`, `:headshot`, `:thumbnails`, `:publish`):

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline@ai-plugins
```

Or as a plugin from a local copy, for one session or to try it:

```sh
claude --plugin-dir /path/to/video-pipeline      # skills: /video-pipeline:setup, :audio, :draft, :clips, :redact, :headshot, :thumbnails, :publish
claude plugin validate /path/to/video-pipeline
```

Or link the skills into one workspace, where they appear as `/setup`, `/audio`, `/draft`, `/clips`, `/redact`, `/headshot`, `/thumbnails` and `/publish`:

```sh
mkdir -p .claude/skills && for s in setup audio draft clips redact headshot thumbnails publish; do ln -s /path/to/video-pipeline/skills/$s .claude/skills/$s; done
```

Keep the package together. Each skill resolves symlinks and finds `../../tools` from its
own directory. Run setup in the channel workspace only when setting up a new channel
or updating its settings.

## The order of work

1. **setup**, once: brand kit, profile, specimen approved, first project folder made.
2. **draft**, per recording: point it at raw footage. It calls on **redact** before the first cut when the
   footage shows a screen, and on **clips** only when the owner asks for a montage or for b-roll from the
   internet (see below).
3. **headshot** uses the configured library or extracts new frames on request. **thumbnails** prepares
   individual concepts or an editable set. See [runtime notes](runtime.md) for provider setup.
4. **publish**, per approved draft. Create editable drafts when Canva is enabled. The owner posts the video by hand.

```
<workspace>/channel.json, brand/
<workspace>/<project>/
    source/                      raw footage as it arrived, never edited
    assets/graphics/             cards and clips made for reuse
    assets/montage/, broll/      with the clips skill: downloads in src/, the built montage and b-roll clips
    content/YYYY-MM-<slug>/      the draft: paper-edit.html and rough-cut-vN.mp4 at the top for the owner;
        edit/                    the edit as data (every JSON file and script), kept out of the way
        work/                    intermediates that can be made again
    published/YYYY-MM-<slug>/    what goes online
    README.md                    build commands, what is blurred, transcript spellings
```

`channel.py project NAME` and `channel.py video PROJECT SLUG` make these folders. Paths written inside the
files in `edit/` are generally relative to the video folder. For `thumbnail_set.py`,
image paths are relative to the JSON file containing them.

## Other people's clips (optional)

The `clips` skill makes two things when the owner asks for them, and nothing otherwise:

- **A montage to open the video.** Short clips and headlines found online come one voice at a time, then pile
  up, then all play at once, and stop on one frame. A silent card asks one question, a second line arrives
  under it, and the owner's first line follows.
- **B-roll over the sections.** Where the owner names a story, a few seconds of the clip or a screenshot of
  the headline lie over their words, silent, labelled, with the camera corner kept on top.

The design tier writes a plan for each (`edit/montage-plan.json`, `edit/broll-plan.json`): which stories,
which words, how fast, where each item lies. The tools fetch only the seconds needed, move every cut onto the
words actually spoken, build the clips in the brand's look and keep a manifest of sources for the credits.
Publishing other people's footage is the owner's decision each time: the skill says so before it starts and
puts it on the review page. `edit.clips` in the profile holds the standing choices (`use`: `when asked` or
`never`).

## Models and agents

The skills sort their steps into two tiers, and the owner's profile says which models serve each
(`working.agents`), by family name and across providers:

- **design**: what is kept and in what order, the outline, every word a viewer reads, judgement calls. One
  full read of the transcript happens here.
- **bulk**: running the tools until the checks pass (the redaction scans, the verify loop, renders, crops).

Either provider can run the entire workflow in one session. When the owner and host
allow delegation and the profile enables it, follow [delegation.md](delegation.md).
The lists set the order of preference for available agents. Set `delegate` to false
to do all work and checks in the current session.

## Speech and screen reading

Two programs do the pipeline's reading. Both run on the owner's machine; nothing is sent anywhere.

- **Speech to text** is faster-whisper (`transcribe.py`), run through `uv` so nothing is installed by hand, on
  the CPU. It gives every word a start and an end time, which is what lets an edit be written as phrases. It is
  used three times per video: on the recording, on each rendered cut to prove the cut says what was meant
  (`verify_cut.py`), and on the Short. The model (`recording.transcribe.model`, default `large-v3-turbo`) is
  downloaded on first use into the Hugging Face cache in the home folder, about 1.6 GB, once.
- **Screen reading** is tesseract (`screen_text.py`). It reads the text on screen three times a second with
  positions, so personal details can be searched for by pattern, boxed and blurred, and so a clean result can be
  proved on the working copy, the cut and the published file. It needs the language data for the screen's
  language (`recording.screen_language`).

`python3 tools/channel.py check --deep` reads a test clip with the screen reader and reports whether the
speech model is downloaded.

## Disk space

A draft of a forty-minute recording leaves two to three gigabytes of intermediates. The rule the skills follow:
an option that is not chosen is deleted when the choice is made (headshot candidates, thumbnails, superseded
cuts), and once a release is accepted `tidy.py --published --apply` clears everything in `work/` that can be made
again, and the cut in the video folder when it is byte-for-byte the published file. What stays is small: `edit/`,
the review page, the transcript, the headshot and the chosen thumbnail. `source/` and `published/` are never
touched.

## By hand

The skills are the documentation of the workflow; the tools also run on their own.

```sh
P="/path/to/video-pipeline/tools"; B="/path/to/workspace/brand/brand.json"      # quoted: paths can hold spaces
ffmpeg -i recording.mp4 -map 0:a:0 -ac 1 -ar 16000 work/audio.wav
uv run --python 3.12 --with faster-whisper "$P"/transcribe.py work/audio.wav work --prompt "names, jargon"
python3 "$P"/cutlist.py resolve work/transcript.json edit/paper-edit.json work/resolved.json --audio work/audio.wav
python3 "$P"/cutlist.py render  work/resolved.json recording.mp4 work/cut.mp4
python3 "$P"/title_card.py "$B" title.mp4 --eyebrow "…" --line "A title." --line "i:Its second line."
python3 "$P"/thumbnail.py "$B" thumb.jpg --image picture.png --image face.jpg --line "Short headline" --line "b:second line."
python3 "$P"/vertical.py edit/reel.json work/short.mp4 --brand "$B" --guides
```

## Licence

Apache 2.0; see `LICENSE`.
