<div align="center">

# 🎬 ai-plugins

**Task coordination and video editing for Claude Code and Codex. Presentation production for Claude Code.**

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin%20marketplace-D97757)](https://code.claude.com)
[![Arch Linux](https://img.shields.io/badge/Arch%20Linux-supported-1793D1?logo=archlinux&logoColor=white)](#-pick-your-platform)
[![Windows](https://img.shields.io/badge/Windows-supported-0078D6?logo=windows&logoColor=white)](#-pick-your-platform)

</div>

---

`ai-plugins` is an open-source [Claude Code](https://code.claude.com) and Codex plugin marketplace.
[GSD](plugins/gsd) coordinates work with an independent reviewer. The media pipelines learn **your**
look and habits and prove that look in a specimen before production. Your brand and profile live in
your own workspace folder, written by the media plugin's `setup` skill.

Video processing runs locally and you publish by hand. On Arch Linux you can opt in to
editable Canva thumbnails. Only approved artwork and public copy go into the design.

## 📦 The plugins

| Plugin | What it does | Platform |
| :- | :- | :-: |
| [`gsd`](plugins/gsd) | Agree on a task in ordinary chat, have one agent implement and a fresh agent verify, then preview and explicitly accept the result. | Linux, local Claude Code and Codex |
| [`video-pipeline`](plugins/arch-linux/video-pipeline) | From raw footage to a release in your own brand: a draft cut planned from the transcript, personal details on screen found and blurred, a headshot picked for the thumbnail, thumbnails, upload text with chapters and a vertical Short. Optionally an intro montage and b-roll from internet clips. | Arch Linux |
| [`video-pipeline-windows`](plugins/windows/video-pipeline-windows) | Windows 10 and 11 edition for Claude Code with local thumbnails. | Windows |
| [`presentation-pipeline`](plugins/arch-linux/presentation-pipeline) | Offline HTML presentations in your own brand: diagrams that build in stages, real product footage, a synchronized notes window, and exports to a zip, a PDF and a video. Reads your brand from a site, a PDF, Office files or nothing at all, and proves every slide in a browser. | Arch Linux |
| [`presentation-pipeline-windows`](plugins/windows/presentation-pipeline-windows) | The same pipeline, patched for Windows 10 and 11. | Windows |

> [!NOTE]
> `video-pipeline` is **English only** for now: recordings spoken in English with an English screen. The profile
> has settings for other languages, but they have not been run.

## 🧭 Pick your platform

### GSD for local Linux

See [GSD installation and first use](plugins/gsd/README.md) for both hosts, required permissions and a
safe trial. Git is strongly recommended and optional. GSD works in ordinary folders without changing
your project's Git history. Its communication addendum is optional.

### Codex on Arch Linux

Codex and Claude Code use the same eight [video-pipeline skills](plugins/arch-linux/video-pipeline/skills),
templates and tools. Install from GitHub with:

```sh
codex plugin marketplace add jedbjorn/ai-plugins
codex plugin add video-pipeline@video-tools
codex plugin list --marketplace video-tools --json
```

For a local checkout, use `codex plugin marketplace add "$PWD"` from the repository root
in the first step. Start a new session in your channel workspace. Keep your channel
configuration, portraits and brand files there. Connect Canva for editable drafts.

### Claude Code

Add the marketplace once and install the variant for your system.

### 🐧 Arch Linux

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline@ai-plugins
/plugin install presentation-pipeline@ai-plugins
```

The Linux variants are where both pipelines were built and tested.

### 🪟 Windows

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline-windows@ai-plugins
/plugin install presentation-pipeline-windows@ai-plugins
```

The Windows variants are newer and less exercised; see the notes under each plugin below.

### From a shell

The same works outside a session:

```sh
claude plugin marketplace add jedbjorn/ai-plugins
claude plugin install <plugin>@ai-plugins
```

For a media plugin, open Claude Code in the folder that will hold your projects and run its **setup** skill. It checks
the programs it needs, asks you the questions it needs answered, and shows you a specimen of your look.

## 🔍 What's inside

<details>
<summary><b>🎬 video-pipeline</b> · footage → draft → release</summary>

<br>

Cuts a long talking recording into a video from its transcript, hides personal details that are on screen, and
packages the release in the owner's own look and voice. The Arch Linux edition has eight skills.

| Skill | What it does |
| :- | :- |
| `setup` | First run: checks the programs, builds the brand kit (colours, fonts, mark, thumbnail layout, card timing) and the channel profile, draws a specimen sheet of every graphic until you approve it, makes the first project folder. |
| [`audio`](plugins/arch-linux/video-pipeline/skills/audio/SKILL.md) | Measure and normalize audio for YouTube, preview background noise and breath reduction, or soften a specific inhale. Runs locally on both platforms. |
| `draft` | Raw footage → transcript → paper edit → verified cut → title and chapter cards, labels and b-roll → a review page of what is in, what is out and what needs a decision. |
| `redact` | Reads the on-screen text of the whole recording, searches it for your privacy list and anything else that looks personal, blurs it in one working copy and proves the result. Called by `draft` before the first cut of a screen recording. |
| `clips` | Optional. An intro montage of short internet clips and headlines that ends on a quiet question card, and b-roll from news clips and page screenshots over the sections, with labels and a credits list. Used only when you ask. |
| `headshot` | Reuse a portrait on Arch Linux or choose a new frame from a numbered contact sheet. |
| `thumbnails` | Arch Linux only. Prepare local proofs and optional editable Canva drafts independently of a release. |
| `publish` | Approved cut → published folder: the final video, a choice of thumbnails in your layout, upload text with chapters, a vertical Short with its cover and its own text. Files only; you upload by hand. |

Both video plugins target −14 integrated LUFS and −1.5 dBTP for drafts and Shorts by default.
Try “Clean up the mic on this recording and give me a before-and-after sample.”
Speech cleanup is optional and uses the existing FFmpeg installation.

**Your two files:** `channel.json` (the profile: presenter, language, facecam corner, transcription spellings,
what must never be on screen, how you publish) and `brand/brand.json` (the look).

**Requirements**

- FFmpeg (`ffmpeg`, `ffprobe`)
- `rsvg-convert` (librsvg)
- ImageMagick (`magick`)
- fontconfig (`fc-match`)
- Tesseract, with the language data for your screen's language (redaction checks)
- `uv` (runs faster-whisper for transcription without a manual install)
- Python 3.10 or newer with Pillow
- Optional, for the `clips` skill only: `yt-dlp` and a Chromium-family browser (Chromium, Chrome, Brave or Edge)

Run `python3 tools/channel.py check` (add `--deep` to test speech and screen reading) to see what is missing.
Speech to text (faster-whisper) and screen reading (Tesseract) both run locally. The first transcription
downloads the speech model, about 1.6 GB for the default `large-v3-turbo`.

**Windows variant (`video-pipeline-windows`)**

- Steps say `python` where Linux says `python3`, since `python3` on Windows only opens the Microsoft Store.
- Tools read and write UTF-8 explicitly, call sub-tools through the running Python, and build a fonts.conf
  that points fontconfig at its own install, so brand fonts are found on Windows. The screen reader takes each
  frame through one pipe, and a thumbnail's `--image C:\path:label` keeps the drive's colon.
- FFmpeg, ImageMagick, Tesseract, uv and yt-dlp install natively (for example with `winget`). `rsvg-convert`
  and fontconfig come from [MSYS2](https://www.msys2.org); put its `ucrt64\bin` folder on your `PATH`.
  `python tools/channel.py check` prints the Windows install command for anything missing.
- For the `clips` skill's page screenshots the installed Edge (or Chrome) is found by itself; no Chromium is needed.
- Run on Windows with test material: the specimen sheet, cut and verify, overlays, redaction blur and screen
  reading, headshots, thumbnails, a vertical Short and a page screenshot through Edge. Not yet run: transcription
  of real footage (the first run downloads the 1.6 GB model) and the `clips` skill's downloads and montage.

Full details: [plugins/arch-linux/video-pipeline/README.md](plugins/arch-linux/video-pipeline/README.md);
Windows notes: [plugins/windows/video-pipeline-windows/README.md](plugins/windows/video-pipeline-windows/README.md)

</details>

<details>
<summary><b>📊 presentation-pipeline</b> · brief → outline → offline deck → zip, PDF, video</summary>

<br>

Makes presentations that open from a folder with no internet, in the owner's own brand. A deck is data
(`deck.json`); a tool builds it, and a headless browser proves every slide at three screen sizes, offline, with
its keys, timing, clips and notes window. Six skills, two agents and the tools they drive.

| Skill | What it does |
| :- | :- |
| `setup` | First run: checks the programs, makes the workspace, records who presents and how, what may never be shown and what gets delivered, then runs `brand`. |
| `brand` | Interviews you and reads whatever shows your brand (a website, a PDF guide, Word, PowerPoint or Excel files, pictures, an old deck). With nothing at all, draws three contrasting directions to choose from. Proved on a specimen deck. |
| `outline` | Brief → story → an outline you approve → `deck.json`. Sorts every claim into real, illustrative or planned. |
| `build` | Draws the staged diagrams, builds the deck and runs the browser checks until they pass; handles your redlines. |
| `footage` | Plans, captures honestly, trims and places real product footage, and keeps a record of what is real. |
| `export` | A zip proved from the unzipped copy, a PDF with one slide per page, a video, and the handoff. |

Agents: **builder** runs the tools on one deck until the checks pass; **reader** reads brand sources and
reports what is in them.

**What a deck does:** opens from `index.html` by double-click with no server or installed fonts; eleven
layouts; diagrams that build stage by stage; silent clips with their own controls; a separate notes window
with the next slide and a clock; scales from projector to laptop to phone; honours reduced motion; prints one
slide per page.

**Your two files:** `presentations.json` (the profile) and `brand/brand.json`, which has the same shape as
video-pipeline's, so one brand file can serve both.

**Requirements**

- Python 3.10 or newer
- An already-installed Chromium-family browser: Chrome, Edge, Chromium or Brave (driven over its DevTools
  protocol; no Node, no Playwright, nothing installed into the browser)
- Pillow (review sheets, reading colours from pictures)
- FFmpeg (clip stills and the video export)
- Optional: poppler (`pdftoppm`, `pdftotext`, `pdffonts`), only to read a brand guide that is a PDF

Run `python3 tools/deck.py check` to see what is there and what is missing. Bundled fonts are open-licence
(SIL OFL: Manrope, Instrument Sans, Instrument Serif, DM Mono).

**Windows variant (`presentation-pipeline-windows`)**

- The tools look for the browser in the usual Windows install folders as well as on the `PATH`, so the Edge
  that comes with Windows is found (`DECK_BROWSER` names another).
- Steps say `python`; files and program output are UTF-8; the browser driver copes with Edge and Chrome handing
  work to a new process and locking their profile until it ends.
- poppler, for PDF brand guides, comes from [MSYS2](https://www.msys2.org); the `pdftotext` that ships with Git
  for Windows is enough for a guide's words.
- Tested end to end on Windows 11 with Edge.

Full details: [plugins/arch-linux/presentation-pipeline/README.md](plugins/arch-linux/presentation-pipeline/README.md);
Windows notes: [plugins/windows/presentation-pipeline-windows/README.md](plugins/windows/presentation-pipeline-windows/README.md)

</details>

## 🗂️ Repository layout

```
ai-plugins/
├── .agents/plugins/
│   └── marketplace.json             Codex marketplace (video-tools)
├── .claude-plugin/
│   └── marketplace.json             the marketplace: ai-plugins, by jedbjorn
├── plugins/
│   ├── gsd/                         → gsd for both hosts
│   ├── arch-linux/
│   │   ├── video-pipeline/          → video-pipeline
│   │   └── presentation-pipeline/   → presentation-pipeline
│   └── windows/
│       ├── video-pipeline-windows/          → video-pipeline-windows
│       └── presentation-pipeline-windows/   → presentation-pipeline-windows
├── LICENSE
└── README.md
```

Each plugin folder holds `.claude-plugin/plugin.json`, `skills/`, `tools/`, `templates/`, its own README and
licence. Keep each plugin folder together. GSD includes matching Codex metadata, three role
skills and local lifecycle hooks. The Arch Linux video plugin also includes
`.codex-plugin/plugin.json`, a Canva app declaration and [shared runtime instructions](plugins/arch-linux/video-pipeline/runtime.md).

### Package video-pipeline

The two marketplaces reference the same plugin folder. Keep the portable manifest
in `packaging/video-pipeline/` until building the ZIP. With a root `plugin.json` in
the checkout, Codex 0.177.3 discovers the skills but skips the Canva app.

Run the offline checks and build from a clean checkout of the release commit.

```sh
python3 -m unittest discover -s tests
mkdir -p dist
git archive --format=zip --output=dist/video-pipeline.zip \
  --add-file=packaging/video-pipeline/plugin.json HEAD:plugins/arch-linux/video-pipeline
```

## 📄 License

Apache 2.0, see [LICENSE](LICENSE). The fonts bundled with presentation-pipeline are under the SIL Open Font
License; each has its licence text beside it.
