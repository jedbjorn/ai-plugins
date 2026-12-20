# Video Pipeline for Windows

**Windows 10 and 11 · Claude Code · English speech and screen text**

Turn a long recording into a cut you can review line by line. Choose what stays in the
transcript, check the video and prepare the files for upload.

[Open an example paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit) · [Video guide](https://jedbjorn.github.io/ai-plugins/video.html) · [Technical reference](REFERENCE.md)

## Copy and paste into your agent

```text
Install video-pipeline-windows@ai-plugins for Claude Code on Windows 10 or 11
from https://github.com/jedbjorn/ai-plugins. Check the installed version, video
tools and MSYS2 fonts. Ask before installing dependencies or downloading the
speech model. Set up my channel in this folder with local thumbnails and show
me a sample of the graphics before working on any footage.
Use docs/agent-install.md in that repository for the installation steps.
```

If the host needs a fresh session, open the same folder and ask it to finish Video Pipeline setup.
Your preferences live in [channel.json](templates/channel.json) and [brand/brand.json](templates/brand/brand.json)
in your workspace. Expect a first-use download of about 1.6 GB for the default speech model.

## From recording to release

> Make a first cut of my demo. Keep the final take of each section, blur email addresses,
> and show me the cuts and the audio joins before you prepare a release.

1. Give the agent a short recording. It works from a copy, finds word timings and scans screen text
   on screen recordings. Tell it which names and details to hide.
2. Open **paper-edit.html** in the episode folder. Expand the cut lines, watch the rough cut
   and listen to close joins. Ask for changes by quoting the words around an edit.
3. Approve a cut. Pick a thumbnail and check the chapters, upload text and optional Short under
   **published/**. You decide when to upload.

| Skill | When to use it |
| --- | --- |
| [Setup](skills/setup/SKILL.md) | Set your fonts, colors, recording habits and privacy list. |
| [Draft](skills/draft/SKILL.md) | Make a cut by matching phrases and re-transcribing the result. |
| [Redact](skills/redact/SKILL.md) | Find and blur sensitive regions in a working copy. |
| [Audio](skills/audio/SKILL.md) | Compare microphone cleanup samples and measure loudness. |
| [Clips](skills/clips/SKILL.md) | Add requested online footage or page captures with credits. |
| [Headshot](skills/headshot/SKILL.md) | Pick a portrait from a numbered contact sheet. |
| [Publish](skills/publish/SKILL.md) | Package an approved cut for manual upload. |

### Windows

Setup checks Python 3.10 or later, Pillow, FFmpeg, ImageMagick, Tesseract, uv, and the MSYS2
UCRT64 builds of librsvg and fontconfig. Edge can capture pages for the optional clips workflow.
If a font falls back to the wrong face, ask the agent to check the MSYS2 tools and regenerate
the specimen before rendering anything else.

This edition makes thumbnails locally. The [Arch Linux edition](../../arch-linux/video-pipeline)
also offers editable Canva layouts. Both use the same channel and brand files. Check paths and
fonts when moving a workspace.

The Windows trials covered sample cuts, overlays, screen reading, blur, thumbnails and a Short.
Real-footage transcription and online montage downloads still need Windows field testing.

## Before sharing

The rendering, speech and screen tools run locally. The agent may send context to its model provider.
Review the final frames yourself, especially notifications that flash by. Check you can use any
outside clips. Rejected options and render intermediates can be removed after decisions, so tell
the agent which versions to keep.

[All plugins](https://jedbjorn.github.io/ai-plugins/) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
